import React from 'react';
import { Mic, MicOff, Volume2, Trash2 } from 'lucide-react';
import { Button } from '../common/Button';

interface VoiceControllerProps {
  isListening: boolean;
  isSpeechAvailable: boolean;
  transcript: string;
  interimTranscript: string;
  audioLevel: number; // 0 to 100
  error: string | null;
  onToggleMicrophone: () => void;
  onClearTranscript: () => void;
}

export const VoiceController: React.FC<VoiceControllerProps> = ({
  isListening,
  isSpeechAvailable,
  transcript,
  interimTranscript,
  audioLevel,
  error,
  onToggleMicrophone,
  onClearTranscript
}) => {
  return (
    <div
      role="region"
      aria-label="Acoustic Voice Interaction & Microphone Controls"
      className="p-5 rounded-2xl bg-slate-900 border border-slate-800 shadow-xl space-y-4"
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <div className="w-9 h-9 rounded-xl bg-slate-800 flex items-center justify-center text-cyan-400">
            <Volume2 className="w-5 h-5" />
          </div>
          <div>
            <h3 className="font-bold text-white text-base">Acoustic Voice Control</h3>
            <p className="text-xs text-slate-400">
              {isListening ? 'Actively listening for auditory instructions' : 'Microphone is currently muted'}
            </p>
          </div>
        </div>

        {/* Tactile Microphone Toggle */}
        <Button
          variant={isListening ? 'danger' : 'primary'}
          size="md"
          onClick={onToggleMicrophone}
          leftIcon={isListening ? <MicOff className="w-5 h-5" /> : <Mic className="w-5 h-5" />}
          aria-label={isListening ? 'Mute microphone (Press M)' : 'Activate microphone (Press M)'}
          aria-pressed={isListening}
        >
          {isListening ? 'Mute Mic (M)' : 'Activate Voice (M)'}
        </Button>
      </div>

      {/* Real-time Decibel VU Level Meter */}
      <div className="space-y-1.5">
        <div className="flex items-center justify-between text-xs font-mono text-slate-400">
          <span>Acoustic Input Level</span>
          <span className={isListening ? 'text-emerald-400 font-bold' : 'text-slate-500'}>
            {isListening ? `${audioLevel}%` : 'Muted'}
          </span>
        </div>
        <div
          role="progressbar"
          aria-valuenow={audioLevel}
          aria-valuemin={0}
          aria-valuemax={100}
          aria-label="Microphone input volume level"
          className="h-3 w-full bg-slate-950 rounded-full overflow-hidden border border-slate-800 p-0.5"
        >
          <div
            className={`h-full rounded-full transition-all duration-75 ${
              audioLevel > 75
                ? 'bg-rose-500'
                : audioLevel > 40
                ? 'bg-amber-400'
                : 'bg-emerald-400'
            }`}
            style={{ width: `${isListening ? Math.max(4, audioLevel) : 0}%` }}
          />
        </div>
      </div>

      {/* Speech-to-Text Transcription Box */}
      <div className="p-3 rounded-xl bg-slate-950/80 border border-slate-800 text-sm">
        <div className="flex items-center justify-between text-xs text-slate-400 mb-2">
          <span className="font-semibold uppercase tracking-wider">Spoken Transcript</span>
          {transcript && (
            <button
              onClick={onClearTranscript}
              className="text-xs text-slate-400 hover:text-rose-400 flex items-center gap-1 focus-visible:outline-none focus-visible:underline"
              aria-label="Clear spoken voice transcript"
            >
              <Trash2 className="w-3.5 h-3.5" />
              <span>Clear</span>
            </button>
          )}
        </div>

        <div className="min-h-[48px] max-h-32 overflow-y-auto text-slate-200 leading-relaxed font-sans">
          {transcript ? (
            <span>
              {transcript} <span className="text-cyan-400 italic">{interimTranscript}</span>
            </span>
          ) : interimTranscript ? (
            <span className="text-cyan-400 italic">{interimTranscript}</span>
          ) : isListening ? (
            <span className="text-slate-500 italic">Listening... speak a command like &ldquo;Where are my keys?&rdquo;</span>
          ) : (
            <span className="text-slate-600 italic">
              {isSpeechAvailable
                ? 'Press "M" to speak a command...'
                : 'Speech recognition not supported in this browser. Use text input below.'}
            </span>
          )}
        </div>
      </div>

      {error && (
        <div role="alert" className="p-2.5 rounded-lg bg-rose-950/50 border border-rose-800 text-xs text-rose-300">
          {error}
        </div>
      )}
    </div>
  );
};
