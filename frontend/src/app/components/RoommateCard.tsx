import { GraduationCap, User, MessageCircle, Heart } from 'lucide-react';
import { ImageWithFallback } from './ImageWithFallback';

interface RoommateCardProps {
  name: string;
  age: number;
  university: string;
  field: string;
  bio: string;
  lifestyle: string[];
  image: string;
  language: 'fr' | 'ar';
}

export function RoommateCard({
  name,
  age,
  university,
  field,
  bio,
  lifestyle,
  image,
  language,
}: RoommateCardProps) {
  const text = {
    fr: {
      years: 'ans',
      message: 'Message',
      match: 'Match',
    },
    ar: {
      years: 'سنة',
      message: 'رسالة',
      match: 'تطابق',
    },
  };

  const t = text[language];

  return (
    <div className="bg-card rounded-lg border border-border overflow-hidden hover:shadow-md transition-shadow">
      <div className="relative aspect-[3/4] bg-muted">
        <ImageWithFallback
          src={image}
          alt={name}
          className="w-full h-full object-cover"
        />
        <div className="absolute bottom-0 left-0 right-0 bg-gradient-to-t from-black/70 to-transparent p-3">
          <h3 className="text-white font-medium text-base">
            {name}, {age} {t.years}
          </h3>
        </div>
      </div>

      <div className="p-3">
        <div className="flex items-start gap-2 mb-2">
          <GraduationCap className="w-4 h-4 text-primary flex-shrink-0 mt-0.5" />
          <div className="flex-1 min-w-0">
            <p className="text-xs font-medium text-foreground line-clamp-1">{university}</p>
            <p className="text-xs text-muted-foreground line-clamp-1">{field}</p>
          </div>
        </div>

        <p className="text-xs text-muted-foreground mb-3 line-clamp-2">{bio}</p>

        <div className="flex flex-wrap gap-1.5 mb-3">
          {lifestyle.map((item) => (
            <span
              key={item}
              className="px-2 py-0.5 bg-muted text-muted-foreground text-xs rounded-full"
            >
              {item}
            </span>
          ))}
        </div>

        <div className="flex gap-2">
          <button className="flex-1 flex items-center justify-center gap-1.5 px-3 py-2 bg-primary text-primary-foreground rounded-lg hover:bg-primary/90 transition-colors text-sm">
            <Heart className="w-4 h-4" />
            {t.match}
          </button>
          <button className="px-3 py-2 border border-border rounded-lg hover:bg-muted transition-colors">
            <MessageCircle className="w-4 h-4 text-muted-foreground" />
          </button>
        </div>
      </div>
    </div>
  );
}
