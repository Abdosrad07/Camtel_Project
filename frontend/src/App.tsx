import { useEffect, useState } from 'react';
import FinanceModule from '@/modules/finance';
import TechModule from '@/modules/tech';
import '@/index.css';

type ModulePath = 'finance' | 'tech' | 'home';

const detectModule = (pathname: string): ModulePath => {
  if (pathname === '/finance' || pathname.startsWith('/finance/')) return 'finance';
  if (pathname === '/tech' || pathname.startsWith('/tech/')) return 'tech';
  return 'home';
};

const Launcher = () => {
  const cards = [
    {
      href: '/tech',
      label: 'Espace Technique',
      desc: 'POSTrack — réseau, DSM, BTS, POS, SIMs et opérations terrain',
      accent: 'indigo',
      icon: '🔧',
    },
    {
      href: '/finance',
      label: 'Espace Financier',
      desc: 'Camtel Pulse — ventes, stocks, achats, prévisions et pilotage',
      accent: 'emerald',
      icon: '💰',
    },
  ];

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col">
      <header className="border-b border-slate-200 bg-white/80 backdrop-blur-sm">
        <div className="max-w-5xl mx-auto px-6 py-4 flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-blue-600 to-indigo-600 flex items-center justify-center text-white font-bold">
            CP
          </div>
          <div>
            <h1 className="text-lg font-semibold text-slate-900">Camtel Pulse</h1>
            <p className="text-xs text-slate-500">Application unifiée</p>
          </div>
        </div>
      </header>

      <main className="flex-1 max-w-5xl mx-auto px-6 py-16 w-full">
        <div className="text-center mb-12">
          <h2 className="text-3xl font-bold text-slate-900 tracking-tight">
            Bienvenue sur votre espace de travail
          </h2>
          <p className="mt-3 text-slate-500">
            Choisissez le module auquel vous souhaitez accéder.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {cards.map((card) => (
            <a
              key={card.href}
              href={card.href}
              className="group flex flex-col p-8 rounded-2xl border-2 border-slate-200 bg-white hover:border-blue-400 hover:shadow-lg transition-all"
            >
              <div className="text-4xl mb-4">{card.icon}</div>
              <h3 className="text-xl font-semibold text-slate-900">{card.label}</h3>
              <p className="mt-2 text-sm text-slate-500 leading-relaxed">{card.desc}</p>
              <span className="mt-6 inline-flex items-center text-sm font-semibold text-blue-600 group-hover:text-blue-700">
                Accéder à l'espace →
              </span>
            </a>
          ))}
        </div>
      </main>
    </div>
  );
};

const App = () => {
  const [module, setModule] = useState<ModulePath>(() => detectModule(window.location.pathname));

  useEffect(() => {
    const onPopState = () => setModule(detectModule(window.location.pathname));
    window.addEventListener('popstate', onPopState);
    return () => window.removeEventListener('popstate', onPopState);
  }, []);

  if (module === 'finance') return <FinanceModule />;
  if (module === 'tech') return <TechModule />;
  return <Launcher />;
};

export default App;
