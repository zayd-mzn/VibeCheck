import { Search, MapPin, DollarSign, Home } from 'lucide-react';

interface SearchBarProps {
  language: 'fr' | 'ar';
}

export function SearchBar({ language }: SearchBarProps) {
  const text = {
    fr: {
      city: 'Ville',
      cities: ['Rabat', 'Casablanca', 'Marrakech', 'Fès', 'Tanger', 'Agadir'],
      budget: 'Budget (DH)',
      budgetPlaceholder: 'ex: 2000-3000',
      type: 'Type de logement',
      types: ['Tous', 'Studio', 'Appartement', 'Chambre', 'Colocation'],
      search: 'Rechercher',
    },
    ar: {
      city: 'المدينة',
      cities: ['الرباط', 'الدار البيضاء', 'مراكش', 'فاس', 'طنجة', 'أكادير'],
      budget: 'الميزانية (درهم)',
      budgetPlaceholder: 'مثال: 2000-3000',
      type: 'نوع السكن',
      types: ['الكل', 'استوديو', 'شقة', 'غرفة', 'سكن مشترك'],
      search: 'بحث',
    },
  };

  const t = text[language];

  return (
    <div className="bg-white rounded-xl shadow-lg border border-border p-4 sm:p-5">
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        <div className="flex items-center gap-2 px-3 py-2 bg-input-background rounded-lg border border-border">
          <MapPin className="w-4 h-4 text-muted-foreground flex-shrink-0" />
          <select className="flex-1 bg-transparent outline-none text-sm">
            <option value="">{t.city}</option>
            {t.cities.map((city) => (
              <option key={city} value={city}>
                {city}
              </option>
            ))}
          </select>
        </div>

        <div className="flex items-center gap-2 px-3 py-2 bg-input-background rounded-lg border border-border">
          <DollarSign className="w-4 h-4 text-muted-foreground flex-shrink-0" />
          <input
            type="text"
            placeholder={t.budgetPlaceholder}
            className="flex-1 bg-transparent outline-none text-sm"
          />
        </div>

        <div className="flex items-center gap-2 px-3 py-2 bg-input-background rounded-lg border border-border">
          <Home className="w-4 h-4 text-muted-foreground flex-shrink-0" />
          <select className="flex-1 bg-transparent outline-none text-sm">
            {t.types.map((type) => (
              <option key={type} value={type}>
                {type}
              </option>
            ))}
          </select>
        </div>

        <button className="flex items-center justify-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:bg-primary/90 transition-colors">
          <Search className="w-4 h-4" />
          <span className="text-sm font-medium">{t.search}</span>
        </button>
      </div>
    </div>
  );
}
