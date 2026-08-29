import { Globe, Menu } from 'lucide-react';
import { useState } from 'react';
import { Link, useNavigate } from 'react-router';

interface HeaderProps {
  language: 'fr' | 'ar';
  onLanguageChange: (lang: 'fr' | 'ar') => void;
}

export function Header({ language, onLanguageChange }: HeaderProps) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const navigate = useNavigate();

  const text = {
    fr: {
      home: 'Accueil',
      search: 'Rechercher',
      roommates: 'Colocataires',
      about: 'À Propos',
      login: 'Connexion',
      signup: 'Inscription',
    },
    ar: {
      home: 'الرئيسية',
      search: 'بحث',
      roommates: 'شركاء السكن',
      about: 'حول',
      login: 'تسجيل الدخول',
      signup: 'إنشاء حساب',
    },
  };

  const t = text[language];

  return (
    <header className="bg-white border-b border-border sticky top-0 z-50 shadow-sm">
      <div className="max-w-7xl mx-auto px-4 py-3">
        <div className="flex items-center justify-between gap-4">
          <div className="flex items-center gap-6">
            <Link to="/" className="flex items-center gap-2">
              <img
                src="/src/imports/image-removebg-preview.png"
                alt="Co-Taleb Logo"
                className="h-10 w-auto"
              />
            </Link>

            <nav className="hidden md:flex items-center gap-5">
              <button
                onClick={() => navigate('/')}
                className="text-sm text-foreground hover:text-primary transition-colors"
              >
                {t.home}
              </button>
              <button className="text-sm text-foreground hover:text-primary transition-colors">
                {t.search}
              </button>
              <button className="text-sm text-foreground hover:text-primary transition-colors">
                {t.roommates}
              </button>
              <button className="text-sm text-foreground hover:text-primary transition-colors">
                {t.about}
              </button>
            </nav>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={() => onLanguageChange(language === 'fr' ? 'ar' : 'fr')}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg hover:bg-muted transition-colors text-sm"
              aria-label="Change language"
            >
              <Globe className="w-4 h-4" />
              <span className="hidden sm:inline">{language === 'fr' ? 'العربية' : 'FR'}</span>
            </button>

            <div className="hidden md:flex items-center gap-2">
              <button
                onClick={() => navigate('/login')}
                className="px-4 py-2 text-sm text-foreground hover:bg-muted rounded-lg transition-colors"
              >
                {t.login}
              </button>
              <button
                onClick={() => navigate('/signup')}
                className="px-4 py-2 text-sm bg-primary text-primary-foreground rounded-lg hover:bg-primary/90 transition-colors"
              >
                {t.signup}
              </button>
            </div>

            <button
              onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
              className="md:hidden p-2 hover:bg-muted rounded-lg"
            >
              <Menu className="w-5 h-5" />
            </button>
          </div>
        </div>

        {mobileMenuOpen && (
          <div className="md:hidden mt-3 pt-3 border-t border-border space-y-2">
            <button
              onClick={() => {
                navigate('/');
                setMobileMenuOpen(false);
              }}
              className="block w-full text-left px-3 py-2 text-sm hover:bg-muted rounded-lg"
            >
              {t.home}
            </button>
            <button className="block w-full text-left px-3 py-2 text-sm hover:bg-muted rounded-lg">
              {t.search}
            </button>
            <button className="block w-full text-left px-3 py-2 text-sm hover:bg-muted rounded-lg">
              {t.roommates}
            </button>
            <button className="block w-full text-left px-3 py-2 text-sm hover:bg-muted rounded-lg">
              {t.about}
            </button>
            <div className="flex gap-2 pt-2">
              <button
                onClick={() => {
                  navigate('/login');
                  setMobileMenuOpen(false);
                }}
                className="flex-1 px-3 py-2 text-sm border border-border rounded-lg"
              >
                {t.login}
              </button>
              <button
                onClick={() => {
                  navigate('/signup');
                  setMobileMenuOpen(false);
                }}
                className="flex-1 px-3 py-2 text-sm bg-primary text-primary-foreground rounded-lg"
              >
                {t.signup}
              </button>
            </div>
          </div>
        )}
      </div>
    </header>
  );
}
