import App from './App';
import './index.css';

// Applique le thème avant le premier rendu React pour éviter le flash clair/sombre.
const savedTheme = localStorage.getItem('camtel-theme');
const initialDark = savedTheme
  ? savedTheme === 'dark'
  : window.matchMedia('(prefers-color-scheme: dark)').matches;
document.documentElement.classList.toggle('dark', initialDark);
document.documentElement.style.colorScheme = initialDark ? 'dark' : 'light';

export default function FinanceModule() {
  return <App />;
}
