import React, { useState, forwardRef } from 'react';
import { Send, CornerDownLeft, Sparkles } from 'lucide-react';
import { Button } from '../common/Button';
import { useAccessibility } from '../../hooks/useAccessibility';

interface CommandInputProps {
  onSendCommand: (command: string) => void;
  isLoading?: boolean;
}

export const CommandInput = forwardRef<HTMLInputElement, CommandInputProps>(
  ({ onSendCommand, isLoading = false }, ref) => {
    const [inputValue, setInputValue] = useState('');
    const { announce, playFeedbackTone } = useAccessibility();

    const handleSubmit = (e?: React.FormEvent) => {
      if (e) e.preventDefault();
      const trimmed = inputValue.trim();
      if (!trimmed || isLoading) return;

      playFeedbackTone('success');
      onSendCommand(trimmed);
      announce(`Command submitted: ${trimmed}`, 'polite');
      setInputValue('');
    };

    const handleExampleClick = (cmd: string) => {
      setInputValue(cmd);
      playFeedbackTone('click');
      announce(`Loaded command template: ${cmd}`, 'polite');
    };

    const quickTemplates = [
      'Find my keys',
      'Describe obstacles ahead',
      'Where is the doorway?',
      'Read text in center'
    ];

    return (
      <div
        role="region"
        aria-label="Accessible Command Input Section"
        className="p-5 rounded-2xl bg-slate-900 border border-slate-800 shadow-xl space-y-3"
      >
        <form onSubmit={handleSubmit} className="space-y-2">
          <div className="flex items-center justify-between">
            <label
              htmlFor="assist-command-input"
              className="text-sm font-bold text-slate-200 flex items-center gap-1.5"
            >
              <span>User Command or Spatial Query</span>
              <kbd className="hidden sm:inline-block px-1.5 py-0.5 text-[10px] font-mono bg-slate-800 text-slate-400 rounded border border-slate-700">
                /
              </kbd>
            </label>
            <span className="text-xs text-slate-400">Press / to focus anytime</span>
          </div>

          <div className="relative flex items-center gap-2">
            <div className="relative flex-1">
              <input
                ref={ref}
                id="assist-command-input"
                type="text"
                value={inputValue}
                onChange={(e) => setInputValue(e.target.value)}
                placeholder="Ask assistant e.g. &ldquo;Find my water bottle&rdquo; or &ldquo;Read label&rdquo;"
                className="w-full px-4 py-3 rounded-xl bg-slate-950 border-2 border-slate-700 text-slate-100 placeholder:text-slate-500 font-medium text-base transition-all
                  focus:outline-none focus:border-cyan-400 focus:ring-4 focus:ring-cyan-500/20"
                aria-describedby="command-input-help"
              />
            </div>

            <Button
              type="submit"
              variant="tactile"
              size="md"
              disabled={!inputValue.trim() || isLoading}
              isLoading={isLoading}
              rightIcon={<Send className="w-4 h-4" />}
              aria-label="Send user command"
            >
              <span className="hidden sm:inline">Send</span>
            </Button>
          </div>

          <p id="command-input-help" className="sr-only">
            Type any assistive query or object identification command and press Enter to dispatch.
          </p>
        </form>

        {/* Quick Suggestion Chips */}
        <div className="pt-1 flex flex-wrap items-center gap-1.5">
          <span className="text-xs text-slate-400 flex items-center gap-1 mr-1">
            <Sparkles className="w-3.5 h-3.5 text-cyan-400" />
            <span>Templates:</span>
          </span>
          {quickTemplates.map((template) => (
            <button
              key={template}
              type="button"
              onClick={() => handleExampleClick(template)}
              className="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs text-slate-300 font-medium transition-colors focus-visible:ring-2 focus-visible:ring-amber-400 focus-visible:outline-none flex items-center gap-1"
            >
              <span>{template}</span>
              <CornerDownLeft className="w-2.5 h-2.5 opacity-50" />
            </button>
          ))}
        </div>
      </div>
    );
  }
);

CommandInput.displayName = 'CommandInput';
