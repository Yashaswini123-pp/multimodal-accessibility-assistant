// src/errors.ts
export class EdgeAIError extends Error {
  constructor(public message: string, public code?: string) {
    super(message);
    this.name = 'EdgeAIError';
  }
}
