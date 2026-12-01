import { Activity, BookOpen, Moon, Sun } from 'lucide-react';

export default function Navbar({ theme, onToggleTheme, onOpenModelInfo }) {
  const dark = theme === 'dark';
  return (
    <header className="app-header print:hidden">
      <a className="skip-link" href="#avaliacao">Ir para a avaliação</a>
      <div className="app-header-inner">
        <a className="brand" href="#topo" aria-label="HospPredict, início">
          <span className="brand-icon"><Activity size={21} aria-hidden="true" /></span>
          <span>HospPredict</span>
        </a>
        <div className="header-actions">
          <button type="button" className="theme-action" onClick={onToggleTheme}
            aria-label={dark ? 'Ativar modo claro' : 'Ativar modo escuro'}
            aria-pressed={dark} title={dark ? 'Ativar modo claro' : 'Ativar modo escuro'}>
            {dark ? <Sun size={18} aria-hidden="true" /> : <Moon size={18} aria-hidden="true" />}
            <span>{dark ? 'Modo claro' : 'Modo escuro'}</span>
          </button>
          <button type="button" className="model-action" onClick={onOpenModelInfo}>
            <BookOpen size={17} aria-hidden="true" /> <span>Metodologia</span>
          </button>
        </div>
      </div>
    </header>
  );
}
