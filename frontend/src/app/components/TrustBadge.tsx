import { ShieldCheck } from 'lucide-react';

interface TrustBadgeProps {
  language: 'fr' | 'ar';
}

export function TrustBadge({ language }: TrustBadgeProps) {
  const text = {
    fr: {
      title: '100% Profils & Annonces Vérifiés',
      subtitle: 'Vérification CIN + Carte Étudiant',
    },
    ar: {
      title: '100% ملفات و إعلانات موثقة',
      subtitle: 'التحقق من البطاقة الوطنية + بطاقة الطالب',
    },
  };

  const t = text[language];

  return (
    <div className="bg-gradient-to-r from-primary/10 to-secondary/10 border border-primary/20 rounded-lg px-4 py-3 flex items-center gap-3">
      <div className="bg-primary/10 rounded-full p-2">
        <ShieldCheck className="w-5 h-5 text-primary" />
      </div>
      <div className="flex-1">
        <p className="text-sm font-medium text-foreground">{t.title}</p>
        <p className="text-xs text-muted-foreground">{t.subtitle}</p>
      </div>
    </div>
  );
}
