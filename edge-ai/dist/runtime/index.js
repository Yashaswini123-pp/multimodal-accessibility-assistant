/**
 * Detect the best available ONNX Runtime execution provider.
 * WebGPU is preferred when the browser advertises the "gpu" object and an adapter can be obtained.
 * Otherwise falls back to the WASM provider which is universally available.
 */
export async function getBestProvider() {
    if (typeof navigator !== 'undefined' && navigator.gpu) {
        try {
            const adapter = await navigator.gpu.requestAdapter();
            if (adapter)
                return 'webgpu';
        }
        catch (_) {
            // ignore and fall back
        }
    }
    return 'wasm';
}
