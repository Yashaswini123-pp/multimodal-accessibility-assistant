import { useState, useEffect, useCallback, useRef } from 'react';
import { useSystemStatus } from './useSystemStatus';
import { useAccessibility } from './useAccessibility';

interface SpeechRecognitionEvent {
  resultIndex: number;
  results: {
    [index: number]: {
      [index: number]: {
        transcript: string;
      };
      isFinal: boolean;
    };
    length: number;
  };
}

interface SpeechRecognitionErrorEvent {
  error: string;
}

interface ISpeechRecognition {
  continuous: boolean;
  interimResults: boolean;
  lang: string;
  start: () => void;
  stop: () => void;
  abort: () => void;
  onresult: ((event: SpeechRecognitionEvent) => void) | null;
  onerror: ((event: SpeechRecognitionErrorEvent) => void) | null;
  onend: (() => void) | null;
}

export const useMicrophone = () => {
  const [isListening, setIsListening] = useState<boolean>(false);
  const [isSpeechAvailable, setIsSpeechAvailable] = useState<boolean>(false);
  const [transcript, setTranscript] = useState<string>('');
  const [interimTranscript, setInterimTranscript] = useState<string>('');
  const [audioLevel, setAudioLevel] = useState<number>(0); // 0 to 100
  const [error, setError] = useState<string | null>(null);

  const { updateHardwareState } = useSystemStatus();
  const { announce, playFeedbackTone } = useAccessibility();

  const streamRef = useRef<MediaStream | null>(null);
  const audioContextRef = useRef<AudioContext | null>(null);
  const analyserRef = useRef<AnalyserNode | null>(null);
  const recognitionRef = useRef<ISpeechRecognition | null>(null);
  const animationFrameRef = useRef<number | null>(null);

  // Initialize SpeechRecognition if supported
  useEffect(() => {
    if (typeof window !== 'undefined') {
      const SpeechRecognitionClass =
        (window as unknown as { SpeechRecognition?: new () => ISpeechRecognition }).SpeechRecognition ||
        (window as unknown as { webkitSpeechRecognition?: new () => ISpeechRecognition }).webkitSpeechRecognition;

      if (SpeechRecognitionClass) {
        setIsSpeechAvailable(true);
        const recognition = new SpeechRecognitionClass();
        recognition.continuous = true;
        recognition.interimResults = true;
        recognition.lang = 'en-US';

        recognition.onresult = (event: SpeechRecognitionEvent) => {
          let currentInterim = '';
          let finalResult = '';

          for (let i = event.resultIndex; i < event.results.length; ++i) {
            if (event.results[i].isFinal) {
              finalResult += event.results[i][0].transcript;
            } else {
              currentInterim += event.results[i][0].transcript;
            }
          }

          if (finalResult) {
            setTranscript((prev) => (prev ? `${prev} ${finalResult}` : finalResult));
            setInterimTranscript('');
          } else {
            setInterimTranscript(currentInterim);
          }
        };

        recognition.onerror = (event: SpeechRecognitionErrorEvent) => {
          if (event.error !== 'no-speech') {
            setError(`Speech recognition notice: ${event.error}`);
          }
        };

        recognition.onend = () => {
          // If state still says listening, restart continuous session
          if (isListening && recognitionRef.current) {
            try {
              recognitionRef.current.start();
            } catch {
              // Ignore restart collision
            }
          }
        };

        recognitionRef.current = recognition;
      }
    }
  }, [isListening]);

  // Audio level analysis loop
  const startLevelMeter = (stream: MediaStream) => {
    try {
      const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      const ctx = new AudioCtx();
      const analyser = ctx.createAnalyser();
      analyser.fftSize = 256;
      const source = ctx.createMediaStreamSource(stream);
      source.connect(analyser);

      audioContextRef.current = ctx;
      analyserRef.current = analyser;

      const dataArray = new Uint8Array(analyser.frequencyBinCount);

      const updateMeter = () => {
        if (!analyserRef.current) return;
        analyserRef.current.getByteFrequencyData(dataArray);

        let sum = 0;
        for (let i = 0; i < dataArray.length; i++) {
          sum += dataArray[i];
        }
        const average = sum / dataArray.length;
        const normalized = Math.min(100, Math.round((average / 128) * 100));
        setAudioLevel(normalized);

        animationFrameRef.current = requestAnimationFrame(updateMeter);
      };

      animationFrameRef.current = requestAnimationFrame(updateMeter);
    } catch {
      // Analyser fallback
    }
  };

  const stopLevelMeter = () => {
    if (animationFrameRef.current) {
      cancelAnimationFrame(animationFrameRef.current);
      animationFrameRef.current = null;
    }
    if (audioContextRef.current) {
      audioContextRef.current.close().catch(() => {});
      audioContextRef.current = null;
    }
    analyserRef.current = null;
    setAudioLevel(0);
  };

  const startMicrophone = useCallback(async () => {
    setError(null);
    try {
      if (typeof navigator === 'undefined' || !navigator.mediaDevices?.getUserMedia) {
        throw new Error('Audio devices are not supported in this browser.');
      }

      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true
        }
      });

      streamRef.current = stream;
      startLevelMeter(stream);

      if (recognitionRef.current) {
        try {
          recognitionRef.current.start();
        } catch {
          // Ignore if already started
        }
      }

      setIsListening(true);
      updateHardwareState('microphone', 'active');
      playFeedbackTone('click');
      announce('Microphone active. Listening for voice commands.', 'polite');
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Microphone access failed';
      const isDenied =
        (err instanceof DOMException && err.name === 'NotAllowedError') ||
        (err instanceof Error && (err.name === 'NotAllowedError' || err.message.toLowerCase().includes('permission')));
      setError(isDenied ? 'Microphone permission was denied. Please allow audio permissions in browser settings.' : msg);
      setIsListening(false);
      updateHardwareState('microphone', isDenied ? 'permission_denied' : 'error');
      playFeedbackTone('warning');
      announce(isDenied ? 'Microphone permission was denied.' : `Microphone error: ${msg}`, 'assertive');
    }
  }, [updateHardwareState, playFeedbackTone, announce]);

  const stopMicrophone = useCallback(() => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }

    stopLevelMeter();

    if (recognitionRef.current) {
      try {
        recognitionRef.current.stop();
      } catch {
        // Ignore
      }
    }

    setIsListening(false);
    updateHardwareState('microphone', 'inactive');
    playFeedbackTone('click');
    announce('Microphone deactivated.', 'polite');
  }, [updateHardwareState, playFeedbackTone, announce]);

  const toggleMicrophone = useCallback(() => {
    if (isListening) {
      stopMicrophone();
    } else {
      startMicrophone();
    }
  }, [isListening, stopMicrophone, startMicrophone]);

  const clearTranscript = useCallback(() => {
    setTranscript('');
    setInterimTranscript('');
  }, []);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((t) => t.stop());
      }
      stopLevelMeter();
      if (recognitionRef.current) {
        try {
          recognitionRef.current.abort();
        } catch {
          // Ignore
        }
      }
    };
  }, []);

  return {
    isListening,
    isSpeechAvailable,
    transcript,
    interimTranscript,
    audioLevel,
    error,
    startMicrophone,
    stopMicrophone,
    toggleMicrophone,
    clearTranscript,
    setTranscript
  };
};
