import { Outlet } from 'react-router';
import { useState } from 'react';
import { Header } from '../components/Header';

export function Root() {
  const [language, setLanguage] = useState<'fr' | 'ar'>('fr');

  return (
    <div className="min-h-screen bg-background">
      <Header language={language} onLanguageChange={setLanguage} />
      <Outlet context={{ language }} />
    </div>
  );
}
