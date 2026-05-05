import { Capacitor } from '@capacitor/core';

export const keyboardHeight = { value: 0 };
const listeners = new Set<(h: number) => void>();

export function onKeyboardChange(cb: (h: number) => void) {
  listeners.add(cb);
  return () => listeners.delete(cb);
}

function emit(h: number) {
  keyboardHeight.value = h;
  document.documentElement.style.setProperty('--kb', `${h}px`);
  listeners.forEach(fn => fn(h));
}

export async function setupKeyboard() {
  if (Capacitor.isNativePlatform?.()) {
    try {
      const { Keyboard } = await import('@capacitor/keyboard');
      // @ts-ignore
      await Keyboard.setResizeMode?.({ mode: 'none' });
      // @ts-ignore
      await Keyboard.setScroll?.({ isDisabled: true });
      Keyboard.addListener('keyboardWillShow', info => emit(info.keyboardHeight));
      Keyboard.addListener('keyboardDidShow', info => emit(info.keyboardHeight));
      Keyboard.addListener('keyboardWillHide', () => emit(0));
      Keyboard.addListener('keyboardDidHide', () => emit(0));
      return;
    } catch (e) {
      console.warn('[keyboard] native plugin unavailable, fallback to web', e);
    }
  }
  const vv = (window as any).visualViewport;
  if (vv) {
    const handler = () => {
      const h = Math.max(0, window.innerHeight - vv.height - vv.offsetTop);
      emit(h);
    };
    vv.addEventListener('resize', handler);
    vv.addEventListener('scroll', handler);
  }
}
