// src/errors.ts
export class EdgeAIError extends Error {
    message;
    code;
    constructor(message, code) {
        super(message);
        this.message = message;
        this.code = code;
        this.name = 'EdgeAIError';
    }
}
