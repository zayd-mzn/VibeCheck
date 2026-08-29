import { useState } from 'react';
import { useOutletContext } from 'react-router';
import { SearchBar } from '../components/SearchBar';
import { TrustBadge } from '../components/TrustBadge';
import { ListingCard } from '../components/ListingCard';
import { RoommateCard } from '../components/RoommateCard';
import { ListingDetail } from '../components/ListingDetail';
import { Users, Home as HomeIcon } from 'lucide-react';

type View = 'listings' | 'roommates';

export function Home() {
  const { language } = useOutletContext<{ language: 'fr' | 'ar' }>();
  const [currentView, setCurrentView] = useState<View>('listings');
  const [selectedListing, setSelectedListing] = useState<string | null>(null);

  const text = {
    fr: {
      hero: 'Trouvez votre logement étudiant idéal au Maroc',
      subtitle: 'Annonces vérifiées • Colocataires compatibles • Paiements sécurisés',
      viewListings: 'Logements',
      viewRoommates: 'Colocataires',
      popularListings: 'Logements Populaires',
      matchingRoommates: 'Colocataires Compatibles',
    },
    ar: {
      hero: 'اعثر على سكن الطلاب المثالي في المغرب',
      subtitle: 'إعلانات موثقة • شركاء سكن متوافقون • مدفوعات آمنة',
      viewListings: 'المساكن',
      viewRoommates: 'شركاء السكن',
      popularListings: 'المساكن الشائعة',
      matchingRoommates: 'شركاء سكن متوافقون',
    },
  };

  const t = text[language];

  const mockListings = [
    {
      id: '1',
      image: 'https://images.unsplash.com/photo-1522708323590-d24dbb6b0267?w=800&q=80',
      price: 2500,
      city: 'Rabat',
      title: 'Studio moderne proche université Mohammed V',
      rating: 4.8,
      reviews: 24,
      verified: true,
      type: 'Studio',
      amenities: ['wifi', 'cuisine', 'parking'],
      address: 'Avenue Hassan II, Agdal',
      description:
        'Studio meublé et équipé situé à proximité des facultés. Idéal pour étudiant, calme et sécurisé. Inclut cuisine équipée, salle de bain privée, et accès WiFi haut débit.',
      images: [
        'https://images.unsplash.com/photo-1522708323590-d24dbb6b0267?w=800&q=80',
        'https://images.unsplash.com/photo-1502672260266-1c1ef2d93688?w=800&q=80',
        'https://images.unsplash.com/photo-1522771739844-6a9f6d5f14af?w=800&q=80',
      ],
      rules: [
        'Pas de tabac à l\'intérieur',
        'Animaux acceptés avec accord préalable',
        'Caution de 1 mois requise',
      ],
      landlordReviews: [
        {
          name: 'Sara M.',
          rating: 5.0,
          comment: 'Propriétaire très réactif et logement conforme aux photos.',
          date: '15 avril 2026',
        },
        {
          name: 'Karim B.',
          rating: 4.5,
          comment: 'Bon logement, bien situé. Quelques petits travaux nécessaires.',
          date: '2 mars 2026',
        },
      ],
    },
    {
      id: '2',
      image: 'https://images.unsplash.com/photo-1502672260266-1c1ef2d93688?w=800&q=80',
      price: 3200,
      city: 'Casablanca',
      title: 'Appartement 2 chambres avec balcon',
      rating: 4.6,
      reviews: 18,
      verified: true,
      type: 'Appartement',
      amenities: ['wifi', 'cuisine', 'climatisation'],
      address: 'Boulevard Zerktouni, Maarif',
      description:
        'Bel appartement de 2 chambres avec salon spacieux et balcon ensoleillé. Proche des commerces et transports en commun. Parfait pour colocation.',
      images: [
        'https://images.unsplash.com/photo-1502672260266-1c1ef2d93688?w=800&q=80',
        'https://images.unsplash.com/photo-1522708323590-d24dbb6b0267?w=800&q=80',
      ],
      rules: [
        'Maximum 2 colocataires',
        'Pas de fêtes bruyantes',
        'Entretien mensuel des espaces communs',
      ],
      landlordReviews: [
        {
          name: 'Fatima Z.',
          rating: 4.8,
          comment: 'Excellent rapport qualité-prix, propriétaire arrangeant.',
          date: '20 avril 2026',
        },
      ],
    },
    {
      id: '3',
      image: 'https://images.unsplash.com/photo-1522771739844-6a9f6d5f14af?w=800&q=80',
      price: 1800,
      city: 'Marrakech',
      title: 'Chambre dans résidence étudiante',
      rating: 4.4,
      reviews: 32,
      verified: true,
      type: 'Chambre',
      amenities: ['wifi', 'laverie', 'tv'],
      address: 'Route de Safi, Gueliz',
      description:
        'Chambre individuelle dans résidence étudiante sécurisée. Espaces communs partagés incluant cuisine, salon et salle d\'étude. Proximité des universités.',
      images: [
        'https://images.unsplash.com/photo-1522771739844-6a9f6d5f14af?w=800&q=80',
      ],
      rules: [
        'Couvre-feu à 23h',
        'Carte étudiante obligatoire',
        'Respect du règlement intérieur',
      ],
      landlordReviews: [
        {
          name: 'Ahmed L.',
          rating: 4.2,
          comment: 'Bien pour le prix, mais espaces communs parfois surpeuplés.',
          date: '10 avril 2026',
        },
      ],
    },
    {
      id: '4',
      image: 'https://images.unsplash.com/photo-1560448204-e02f11c3d0e2?w=800&q=80',
      price: 2800,
      city: 'Rabat',
      title: 'Colocation spacieuse avec terrasse',
      rating: 4.9,
      reviews: 15,
      verified: true,
      type: 'Colocation',
      amenities: ['wifi', 'cuisine', 'parking', 'climatisation'],
      address: 'Hay Riad',
      description:
        'Grande colocation de 3 chambres avec terrasse panoramique. Quartier résidentiel calme et sécurisé. Idéal pour étudiants sérieux.',
      images: [
        'https://images.unsplash.com/photo-1560448204-e02f11c3d0e2?w=800&q=80',
      ],
      rules: [
        'Planning de ménage partagé',
        'Contribution aux charges communes',
        'Profil étudiant requis',
      ],
      landlordReviews: [
        {
          name: 'Salma H.',
          rating: 5.0,
          comment: 'Parfait ! Ambiance conviviale et propriétaire à l\'écoute.',
          date: '1 mai 2026',
        },
      ],
    },
    {
      id: '5',
      image: 'https://images.unsplash.com/photo-1536376072261-38c75010e6c9?w=800&q=80',
      price: 2200,
      city: 'Fès',
      title: 'Petit appartement centre-ville',
      rating: 4.3,
      reviews: 21,
      verified: false,
      type: 'Studio',
      amenities: ['wifi', 'cuisine'],
      address: 'Avenue Allal Ben Abdellah',
      description:
        'Studio fonctionnel au cœur de Fès. Proche de toutes commodités et des facultés. Meublé avec le nécessaire pour un étudiant.',
      images: [
        'https://images.unsplash.com/photo-1536376072261-38c75010e6c9?w=800&q=80',
      ],
      rules: [
        'Bail de 6 mois minimum',
        'Pas de sous-location',
        'Préavis de 1 mois',
      ],
      landlordReviews: [
        {
          name: 'Youssef K.',
          rating: 4.0,
          comment: 'Correct pour le prix, quartier vivant.',
          date: '5 avril 2026',
        },
      ],
    },
    {
      id: '6',
      image: 'https://images.unsplash.com/photo-1493809842364-78817add7ffb?w=800&q=80',
      price: 3500,
      city: 'Casablanca',
      title: 'Appartement standing avec vue mer',
      rating: 4.7,
      reviews: 12,
      verified: true,
      type: 'Appartement',
      amenities: ['wifi', 'cuisine', 'parking', 'climatisation', 'tv'],
      address: 'Corniche Ain Diab',
      description:
        'Superbe appartement meublé avec vue sur l\'océan. Tout confort, idéal pour étudiants cherchant qualité et calme. Résidence avec gardiennage.',
      images: [
        'https://images.unsplash.com/photo-1493809842364-78817add7ffb?w=800&q=80',
      ],
      rules: [
        'Résidence calme uniquement',
        'Pas d\'animaux',
        'Assurance habitation obligatoire',
      ],
      landlordReviews: [
        {
          name: 'Leila A.',
          rating: 4.9,
          comment: 'Magnifique logement, propriétaire professionnel.',
          date: '12 mai 2026',
        },
      ],
    },
  ];

  const mockRoommates = [
    {
      name: 'Yassine',
      age: 21,
      university: 'Université Mohammed V',
      field: 'Informatique',
      bio: 'Étudiant calme cherchant colocataire organisé. J\'aime la lecture et le sport.',
      lifestyle: ['Non-fumeur', 'Organisé', 'Sport'],
      image: 'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=400&q=80',
    },
    {
      name: 'Salma',
      age: 20,
      university: 'Université Hassan II',
      field: 'Médecine',
      bio: 'Future médecin cherchant environnement studieux et convivial.',
      lifestyle: ['Studieuse', 'Calme', 'Cuisine'],
      image: 'https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=400&q=80',
    },
    {
      name: 'Amine',
      age: 22,
      university: 'ENSAM Casablanca',
      field: 'Génie Mécanique',
      bio: 'Ingénieur en devenir, j\'apprécie le calme mais aussi les discussions enrichissantes.',
      lifestyle: ['Créatif', 'Sociable', 'Musique'],
      image: 'https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=400&q=80',
    },
    {
      name: 'Fatima',
      age: 19,
      university: 'Université Cadi Ayyad',
      field: 'Économie',
      bio: 'Étudiante sérieuse cherchant colocation féminine dans un quartier calme.',
      lifestyle: ['Organisée', 'Non-fumeuse', 'Yoga'],
      image: 'https://images.unsplash.com/photo-1438761681033-6461ffad8d80?w=400&q=80',
    },
  ];

  const detailedListings = mockListings.map((listing) => ({
    ...listing,
    amenities: listing.amenities.map((a) => ({
      icon: a,
      label:
        language === 'fr'
          ? { wifi: 'WiFi', cuisine: 'Cuisine', parking: 'Parking', climatisation: 'Climatisation', laverie: 'Laverie', tv: 'TV' }[a] || a
          : { wifi: 'واي فاي', cuisine: 'مطبخ', parking: 'موقف سيارات', climatisation: 'تكييف', laverie: 'مغسلة', tv: 'تلفزيون' }[a] || a,
    })),
  }));

  const selectedListingData = detailedListings.find((l) => l.id === selectedListing);

  return (
    <>
      <div className="bg-gradient-to-br from-primary/5 to-secondary/5 border-b border-border">
        <div className="max-w-7xl mx-auto px-4 py-8 sm:py-12">
          <div className="text-center mb-6">
            <h1 className="text-3xl sm:text-4xl mb-3">{t.hero}</h1>
            <p className="text-muted-foreground">{t.subtitle}</p>
          </div>

          <div className="max-w-4xl mx-auto space-y-4">
            <SearchBar language={language} />
            <TrustBadge language={language} />
          </div>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-4 py-6">
        <div className="flex items-center gap-2 mb-6 border-b border-border">
          <button
            onClick={() => setCurrentView('listings')}
            className={`flex items-center gap-2 px-4 py-3 border-b-2 transition-colors ${
              currentView === 'listings'
                ? 'border-primary text-primary'
                : 'border-transparent text-muted-foreground hover:text-foreground'
            }`}
          >
            <HomeIcon className="w-4 h-4" />
            <span className="font-medium text-sm">{t.viewListings}</span>
          </button>
          <button
            onClick={() => setCurrentView('roommates')}
            className={`flex items-center gap-2 px-4 py-3 border-b-2 transition-colors ${
              currentView === 'roommates'
                ? 'border-primary text-primary'
                : 'border-transparent text-muted-foreground hover:text-foreground'
            }`}
          >
            <Users className="w-4 h-4" />
            <span className="font-medium text-sm">{t.viewRoommates}</span>
          </button>
        </div>

        {currentView === 'listings' ? (
          <div>
            <h2 className="mb-4">{t.popularListings}</h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
              {mockListings.map((listing) => (
                <div key={listing.id} onClick={() => setSelectedListing(listing.id)}>
                  <ListingCard {...listing} language={language} />
                </div>
              ))}
            </div>
          </div>
        ) : (
          <div>
            <h2 className="mb-4">{t.matchingRoommates}</h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              {mockRoommates.map((roommate) => (
                <RoommateCard key={roommate.name} {...roommate} language={language} />
              ))}
            </div>
          </div>
        )}
      </div>

      {selectedListingData && (
        <ListingDetail
          listing={selectedListingData}
          language={language}
          onClose={() => setSelectedListing(null)}
        />
      )}
    </>
  );
}
