import { useEffect } from 'react';

export function useTheme() {
  useEffect(() => {
    const root = document.documentElement;
    root.classList.remove('dark');
    root.removeAttribute('data-theme');
    localStorage.removeItem('clipsearch-theme');
  }, []);

  return { theme: 'light' as const };
}
