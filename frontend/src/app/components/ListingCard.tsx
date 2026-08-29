import { MapPin, Star, BadgeCheck, Wifi, Utensils, Car } from 'lucide-react';
import { ImageWithFallback } from './ImageWithFallback';

interface ListingCardProps {
  image: string;
  price: number;
  city: string;
  title: string;
  rating: number;
  reviews: number;
  verified: boolean;
  type: string;
  amenities: string[];
  language: 'fr' | 'ar';
}

export function ListingCard({
  image,
  price,
  city,
  title,
  rating,
  reviews,
  verified,
  type,
  amenities,
  language,
}: ListingCardProps) {
  const text = {
    fr: {
      perMonth: '/mois',
      verified: 'Vérifié',
      reviews: 'avis',
    },
    ar: {
      perMonth: '/شهر',
      verified: 'موثق',
      reviews: 'تقييم',
    },
  };

  const t = text[language];

  const amenityIcons: Record<string, any> = {
    wifi: Wifi,
    cuisine: Utensils,
    parking: Car,
  };

  return (
    <div className="bg-card rounded-lg border border-border overflow-hidden hover:shadow-lg transition-shadow cursor-pointer group">
      <div className="relative aspect-[4/3] overflow-hidden">
        <ImageWithFallback
          src={image}
          alt={title}
          className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
        />
        {verified && (
          <div className="absolute top-2 right-2 bg-verified-badge text-white px-2 py-1 rounded-md flex items-center gap-1 text-xs font-medium shadow-lg">
            <BadgeCheck className="w-3.5 h-3.5" />
            {t.verified}
          </div>
        )}
        <div className="absolute top-2 left-2 bg-white/95 backdrop-blur-sm px-2 py-1 rounded-md text-xs font-medium">
          {type}
        </div>
      </div>

      <div className="p-3">
        <div className="flex items-start justify-between gap-2 mb-2">
          <h3 className="text-sm font-medium text-foreground line-clamp-1 flex-1">
            {title}
          </h3>
          <div className="text-primary font-bold text-base whitespace-nowrap">
            {price} DH
            <span className="text-xs text-muted-foreground font-normal">{t.perMonth}</span>
          </div>
        </div>

        <div className="flex items-center gap-1.5 text-xs text-muted-foreground mb-2">
          <MapPin className="w-3.5 h-3.5" />
          <span>{city}</span>
        </div>

        <div className="flex items-center justify-between">
          <div className="flex items-center gap-1">
            <Star className="w-3.5 h-3.5 fill-accent text-accent" />
            <span className="text-xs font-medium">{rating.toFixed(1)}</span>
            <span className="text-xs text-muted-foreground">
              ({reviews} {t.reviews})
            </span>
          </div>

          <div className="flex items-center gap-1.5">
            {amenities.slice(0, 3).map((amenity) => {
              const Icon = amenityIcons[amenity] || Wifi;
              return (
                <div
                  key={amenity}
                  className="w-6 h-6 bg-muted rounded flex items-center justify-center"
                  title={amenity}
                >
                  <Icon className="w-3.5 h-3.5 text-muted-foreground" />
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
}
