import { vi } from "vitest";
class IO { observe() {} unobserve() {} disconnect() {} }
globalThis.IntersectionObserver = IO;
window.matchMedia = window.matchMedia || ((q) => ({ matches: false, media: q, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} }));
HTMLCanvasElement.prototype.getContext = () => null;
Element.prototype.scrollIntoView = vi.fn();
Element.prototype.scrollBy = vi.fn();
globalThis.URL.createObjectURL = vi.fn(() => "blob:x"); globalThis.URL.revokeObjectURL = vi.fn();
