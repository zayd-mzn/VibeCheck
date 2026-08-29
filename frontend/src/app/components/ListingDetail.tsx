import {
  MapPin,
  Star,
  BadgeCheck,
  Wifi,
  Utensils,
  Car,
  Tv,
  Wind,
  Shirt,
  X,
  ChevronLeft,
  ChevronRight,
} from 'lucide-react';
import { useState } from 'react';
import { ImageWithFallback } from './ImageWithFallback';

interface ListingDetailProps {
  listing: {
    id: string;
    title: string;
    images: string[];
    price: number;
    city: string;
    address: string;
    rating: number;
    reviews: number;
    verified: boolean;
    type: string;
    description: string;
    amenities: Array<{ icon: string; label: string }>;
    rules: string[];
    landlordReviews: Array<{ name: string; rating: number; comment: string; date: string }>;
  };
  language: 'fr' | 'ar';
  onClose: () => void;
}

export function ListingDetail({ listing, language, onClose }: ListingDetailProps) {
  const [currentImageIndex, setCurrentImageIndex] = useState(0);

  const text = {
    fr: {
      perMonth: '/mois',
      verified: 'Vérifié',
      reviews: 'avis',
      description: 'Description',
      amenities: 'Équipements',
      rules: 'Règles du logement',
      landlordReviews: 'Avis sur le propriétaire',
      bookNow: 'Réserver & Générer Contrat',
      legalNotice: 'Conforme à la Loi 67-12',
      paymentMethods: 'Modes de paiement',
      cih: 'CIH Bank',
      bp: 'Banque Populaire',
      cmi: 'CMI',
      transfer: 'Virement Bancaire',
    },
    ar: {
      perMonth: '/شهر',
      verified: 'موثق',
      reviews: 'تقييم',
      description: 'الوصف',
      amenities: 'المرافق',
      rules: 'قواعد السكن',
      landlordReviews: 'تقييمات المالك',
      bookNow: 'حجز و إنشاء العقد',
      legalNotice: 'متوافق مع القانون 67-12',
      paymentMethods: 'طرق الدفع',
      cih: 'بنك CIH',
      bp: 'البنك الشعبي',
      cmi: 'CMI',
      transfer: 'تحويل بنكي',
    },
  };

  const t = text[language];

  const amenityIcons: Record<string, any> = {
    wifi: Wifi,
    cuisine: Utensils,
    parking: Car,
    tv: Tv,
    climatisation: Wind,
    laverie: Shirt,
  };

  const nextImage = () => {
    setCurrentImageIndex((prev) => (prev + 1) % listing.images.length);
  };

  const prevImage = () => {
    setCurrentImageIndex((prev) => (prev - 1 + listing.images.length) % listing.images.length);
  };

  return (
    <div className="fixed inset-0 bg-black/50 z-50 overflow-y-auto">
      <div className="min-h-screen px-4 py-8">
        <div className="max-w-5xl mx-auto bg-card rounded-xl shadow-2xl overflow-hidden">
          <div className="sticky top-0 bg-card border-b border-border px-4 py-3 flex items-center justify-between z-10">
            <h2 className="font-medium text-lg">{listing.title}</h2>
            <button
              onClick={onClose}
              className="p-2 hover:bg-muted rounded-lg transition-colors"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          <div className="p-4 sm:p-6">
            <div className="relative aspect-video rounded-lg overflow-hidden mb-4 bg-muted">
              <ImageWithFallback
                src={listing.images[currentImageIndex]}
                alt={listing.title}
                className="w-full h-full object-cover"
              />
              {listing.verified && (
                <div className="absolute top-3 right-3 bg-verified-badge text-white px-3 py-1.5 rounded-lg flex items-center gap-1.5 text-sm font-medium shadow-lg">
                  <BadgeCheck className="w-4 h-4" />
                  {t.verified}
                </div>
              )}
              {listing.images.length > 1 && (
                <>
                  <button
                    onClick={prevImage}
                    className="absolute left-3 top-1/2 -translate-y-1/2 bg-white/90 hover:bg-white p-2 rounded-full shadow-lg transition-colors"
                  >
                    <ChevronLeft className="w-5 h-5" />
                  </button>
                  <button
                    onClick={nextImage}
                    className="absolute right-3 top-1/2 -translate-y-1/2 bg-white/90 hover:bg-white p-2 rounded-full shadow-lg transition-colors"
                  >
                    <ChevronRight className="w-5 h-5" />
                  </button>
                  <div className="absolute bottom-3 left-1/2 -translate-x-1/2 flex gap-1.5">
                    {listing.images.map((_, idx) => (
                      <div
                        key={idx}
                        className={`h-1.5 rounded-full transition-all ${
                          idx === currentImageIndex
                            ? 'w-6 bg-white'
                            : 'w-1.5 bg-white/50'
                        }`}
                      />
                    ))}
                  </div>
                </>
              )}
            </div>

            <div className="grid lg:grid-cols-3 gap-6">
              <div className="lg:col-span-2 space-y-5">
                <div>
                  <div className="flex items-start justify-between gap-4 mb-3">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-2">
                        <MapPin className="w-4 h-4 text-muted-foreground" />
                        <span className="text-sm text-muted-foreground">
                          {listing.address}, {listing.city}
                        </span>
                      </div>
                      <div className="flex items-center gap-2">
                        <Star className="w-4 h-4 fill-accent text-accent" />
                        <span className="text-sm font-medium">
                          {listing.rating.toFixed(1)}
                        </span>
                        <span className="text-sm text-muted-foreground">
                          ({listing.reviews} {t.reviews})
                        </span>
                      </div>
                    </div>
                    <div className="text-right">
                      <div className="text-2xl font-bold text-primary">{listing.price} DH</div>
                      <div className="text-sm text-muted-foreground">{t.perMonth}</div>
                    </div>
                  </div>
                </div>

                <div>
                  <h3 className="font-medium mb-2">{t.description}</h3>
                  <p className="text-sm text-muted-foreground leading-relaxed">
                    {listing.description}
                  </p>
                </div>

                <div>
                  <h3 className="font-medium mb-3">{t.amenities}</h3>
                  <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                    {listing.amenities.map((amenity) => {
                      const Icon = amenityIcons[amenity.icon] || Wifi;
                      return (
                        <div
                          key={amenity.label}
                          className="flex items-center gap-2 px-3 py-2 bg-muted rounded-lg"
                        >
                          <Icon className="w-4 h-4 text-primary" />
                          <span className="text-sm">{amenity.label}</span>
                        </div>
                      );
                    })}
                  </div>
                </div>

                <div>
                  <h3 className="font-medium mb-2">{t.rules}</h3>
                  <ul className="space-y-1.5">
                    {listing.rules.map((rule, idx) => (
                      <li key={idx} className="text-sm text-muted-foreground flex items-start gap-2">
                        <span className="text-primary mt-1">•</span>
                        {rule}
                      </li>
                    ))}
                  </ul>
                </div>

                <div>
                  <h3 className="font-medium mb-3">{t.landlordReviews}</h3>
                  <div className="space-y-3">
                    {listing.landlordReviews.map((review, idx) => (
                      <div key={idx} className="bg-muted rounded-lg p-3">
                        <div className="flex items-center justify-between mb-2">
                          <span className="text-sm font-medium">{review.name}</span>
                          <div className="flex items-center gap-1">
                            <Star className="w-3.5 h-3.5 fill-accent text-accent" />
                            <span className="text-xs">{review.rating.toFixed(1)}</span>
                          </div>
                        </div>
                        <p className="text-xs text-muted-foreground mb-1">{review.comment}</p>
                        <p className="text-xs text-muted-foreground">{review.date}</p>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              <div className="lg:col-span-1">
                <div className="bg-muted rounded-xl p-4 sticky top-20">
                  <h3 className="font-medium mb-3">{t.paymentMethods}</h3>
                  <div className="space-y-2 mb-4">
                    <div className="flex items-center gap-2 px-3 py-2 bg-card rounded-lg text-sm">
                      <div className="w-8 h-8 bg-primary/10 rounded flex items-center justify-center text-xs font-bold text-primary">
                        CIH
                      </div>
                      {t.cih}
                    </div>
                    <div className="flex items-center gap-2 px-3 py-2 bg-card rounded-lg text-sm">
                      <div className="w-8 h-8 bg-secondary/10 rounded flex items-center justify-center text-xs font-bold text-secondary">
                        BP
                      </div>
                      {t.bp}
                    </div>
                    <div className="flex items-center gap-2 px-3 py-2 bg-card rounded-lg text-sm">
                      <div className="w-8 h-8 bg-accent/10 rounded flex items-center justify-center text-xs font-bold text-accent">
                        CMI
                      </div>
                      {t.cmi}
                    </div>
                    <div className="flex items-center gap-2 px-3 py-2 bg-card rounded-lg text-sm">
                      <div className="w-8 h-8 bg-muted-foreground/10 rounded flex items-center justify-center text-xs">
                        💳
                      </div>
                      {t.transfer}
                    </div>
                  </div>

                  <button className="w-full bg-primary text-primary-foreground py-3 rounded-lg font-medium hover:bg-primary/90 transition-colors mb-2">
                    {t.bookNow}
                  </button>
                  <p className="text-xs text-center text-muted-foreground">{t.legalNotice}</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
