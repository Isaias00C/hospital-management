import { useEffect, useState } from 'react';

const KEY = 'hosppredict-theme';
const systemDark = () => window.matchMedia('(prefers-color-scheme: dark)').matches;

function initialTheme() {
  try {
    const saved = window.localStorage.getItem(KEY);
    if (saved === 'light' || saved === 'dark') return saved;
  } catch { /* A preferência do sistema continua disponível. */ }
  return systemDark() ? 'dark' : 'light';
}

export default function useTheme() {
  const [theme, setTheme] = useState(initialTheme);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    document.documentElement.style.colorScheme = theme;
    document.querySelector('meta[name="theme-color"]')?.setAttribute(
      'content', theme === 'dark' ? '#0d1c30' : '#f3f6fb'
    );
  }, [theme]);

  useEffect(() => {
    const media = window.matchMedia('(prefers-color-scheme: dark)');
    const onChange = () => {
      try {
        if (window.localStorage.getItem(KEY)) return;
      } catch { /* Sem armazenamento, seguimos a preferência do sistema. */ }
      setTheme(media.matches ? 'dark' : 'light');
    };
    media.addEventListener('change', onChange);
    return () => media.removeEventListener('change', onChange);
  }, []);

  const toggleTheme = () => {
    setTheme((current) => {
      const next = current === 'light' ? 'dark' : 'light';
      try { window.localStorage.setItem(KEY, next); } catch { /* Alternância ainda funciona. */ }
      return next;
    });
  };

  return { theme, toggleTheme };
}
