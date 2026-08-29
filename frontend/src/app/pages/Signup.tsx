import { useState } from 'react';
import { useNavigate, Link, useOutletContext } from 'react-router';
import { Mail, Lock, User, GraduationCap, Phone, Eye, EyeOff, Upload } from 'lucide-react';

export function Signup() {
  const navigate = useNavigate();
  const { language } = useOutletContext<{ language: 'fr' | 'ar' }>();
  const [showPassword, setShowPassword] = useState(false);
  const [step, setStep] = useState(1);
  const [formData, setFormData] = useState({
    fullName: '',
    email: '',
    phone: '',
    password: '',
    confirmPassword: '',
    university: '',
    studentId: '',
    cin: '',
  });

  const text = {
    fr: {
      title: 'Créer un compte',
      subtitle: 'Rejoignez Co-Taleb aujourd\'hui',
      step1Title: 'Informations personnelles',
      step2Title: 'Vérification étudiante',
      fullName: 'Nom complet',
      fullNamePlaceholder: 'Prénom Nom',
      email: 'Adresse email',
      emailPlaceholder: 'exemple@email.com',
      phone: 'Téléphone',
      phonePlaceholder: '+212 6XX XXX XXX',
      password: 'Mot de passe',
      passwordPlaceholder: 'Minimum 8 caractères',
      confirmPassword: 'Confirmer le mot de passe',
      confirmPasswordPlaceholder: 'Retapez votre mot de passe',
      university: 'Université',
      universityPlaceholder: 'Sélectionnez votre université',
      studentId: 'Numéro étudiant',
      studentIdPlaceholder: 'Votre numéro de carte étudiante',
      cin: 'Numéro CIN',
      cinPlaceholder: 'Votre numéro de carte d\'identité',
      uploadStudentCard: 'Carte Étudiant (Photo)',
      uploadCIN: 'CIN (Photo)',
      continueButton: 'Continuer',
      backButton: 'Retour',
      signupButton: 'Créer mon compte',
      alreadyAccount: 'Vous avez déjà un compte ?',
      loginLink: 'Se connecter',
      verification: 'Vérification 100% sécurisée',
      verificationText: 'Vos documents sont cryptés et utilisés uniquement pour vérifier votre identité étudiante.',
    },
    ar: {
      title: 'إنشاء حساب',
      subtitle: 'انضم إلى Co-Taleb اليوم',
      step1Title: 'المعلومات الشخصية',
      step2Title: 'التحقق من الطالب',
      fullName: 'الاسم الكامل',
      fullNamePlaceholder: 'الاسم الأول الاسم الأخير',
      email: 'البريد الإلكتروني',
      emailPlaceholder: 'exemple@email.com',
      phone: 'الهاتف',
      phonePlaceholder: '+212 6XX XXX XXX',
      password: 'كلمة المرور',
      passwordPlaceholder: 'الحد الأدنى 8 أحرف',
      confirmPassword: 'تأكيد كلمة المرور',
      confirmPasswordPlaceholder: 'أعد إدخال كلمة المرور',
      university: 'الجامعة',
      universityPlaceholder: 'اختر جامعتك',
      studentId: 'رقم الطالب',
      studentIdPlaceholder: 'رقم بطاقة الطالب الخاصة بك',
      cin: 'رقم البطاقة الوطنية',
      cinPlaceholder: 'رقم بطاقة الهوية الخاصة بك',
      uploadStudentCard: 'بطاقة الطالب (صورة)',
      uploadCIN: 'البطاقة الوطنية (صورة)',
      continueButton: 'متابعة',
      backButton: 'رجوع',
      signupButton: 'إنشاء حسابي',
      alreadyAccount: 'لديك حساب بالفعل؟',
      loginLink: 'تسجيل الدخول',
      verification: 'التحقق 100% آمن',
      verificationText: 'يتم تشفير مستنداتك وتستخدم فقط للتحقق من هويتك الطلابية.',
    },
  };

  const t = text[language];

  const universities = [
    'Université Mohammed V - Rabat',
    'Université Hassan II - Casablanca',
    'Université Cadi Ayyad - Marrakech',
    'Université Sidi Mohamed Ben Abdellah - Fès',
    'Université Abdelmalek Essaâdi - Tanger',
    'Université Ibn Zohr - Agadir',
    'Université Mohammed Premier - Oujda',
    'Université Hassan Premier - Settat',
  ];

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    setFormData({
      ...formData,
      [e.target.name]: e.target.value,
    });
  };

  const handleStep1Submit = (e: React.FormEvent) => {
    e.preventDefault();
    if (formData.password !== formData.confirmPassword) {
      alert(language === 'fr' ? 'Les mots de passe ne correspondent pas' : 'كلمات المرور غير متطابقة');
      return;
    }
    setStep(2);
  };

  const handleStep2Submit = (e: React.FormEvent) => {
    e.preventDefault();
    console.log('Signup data:', formData);
    navigate('/');
  };

  return (
    <div className="min-h-[calc(100vh-64px)] flex items-center justify-center px-4 py-12 bg-gradient-to-br from-primary/5 to-secondary/5">
      <div className="w-full max-w-2xl">
        <div className="bg-card rounded-2xl shadow-xl border border-border p-8">
          <div className="text-center mb-8">
            <img
              src="/src/imports/image-removebg-preview.png"
              alt="Co-Taleb Logo"
              className="h-16 w-auto mx-auto mb-4"
            />
            <h1 className="text-2xl mb-2">{t.title}</h1>
            <p className="text-sm text-muted-foreground">{t.subtitle}</p>
          </div>

          <div className="flex items-center justify-center mb-8">
            <div className="flex items-center gap-2">
              <div
                className={`w-8 h-8 rounded-full flex items-center justify-center text-sm font-medium ${
                  step >= 1
                    ? 'bg-primary text-primary-foreground'
                    : 'bg-muted text-muted-foreground'
                }`}
              >
                1
              </div>
              <div
                className={`w-16 h-0.5 ${step >= 2 ? 'bg-primary' : 'bg-muted'}`}
              ></div>
              <div
                className={`w-8 h-8 rounded-full flex items-center justify-center text-sm font-medium ${
                  step >= 2
                    ? 'bg-primary text-primary-foreground'
                    : 'bg-muted text-muted-foreground'
                }`}
              >
                2
              </div>
            </div>
          </div>

          {step === 1 ? (
            <form onSubmit={handleStep1Submit} className="space-y-4">
              <h3 className="font-medium mb-4">{t.step1Title}</h3>

              <div className="grid sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm mb-2">{t.fullName}</label>
                  <div className="relative">
                    <User className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
                    <input
                      type="text"
                      name="fullName"
                      value={formData.fullName}
                      onChange={handleChange}
                      placeholder={t.fullNamePlaceholder}
                      className="w-full pl-10 pr-4 py-2.5 bg-input-background border border-border rounded-lg outline-none focus:ring-2 focus:ring-primary/50 transition-all"
                      required
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-sm mb-2">{t.email}</label>
                  <div className="relative">
                    <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
                    <input
                      type="email"
                      name="email"
                      value={formData.email}
                      onChange={handleChange}
                      placeholder={t.emailPlaceholder}
                      className="w-full pl-10 pr-4 py-2.5 bg-input-background border border-border rounded-lg outline-none focus:ring-2 focus:ring-primary/50 transition-all"
                      required
                    />
                  </div>
                </div>
              </div>

              <div>
                <label className="block text-sm mb-2">{t.phone}</label>
                <div className="relative">
                  <Phone className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
                  <input
                    type="tel"
                    name="phone"
                    value={formData.phone}
                    onChange={handleChange}
                    placeholder={t.phonePlaceholder}
                    className="w-full pl-10 pr-4 py-2.5 bg-input-background border border-border rounded-lg outline-none focus:ring-2 focus:ring-primary/50 transition-all"
                    required
                  />
                </div>
              </div>

              <div className="grid sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm mb-2">{t.password}</label>
                  <div className="relative">
                    <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
                    <input
                      type={showPassword ? 'text' : 'password'}
                      name="password"
                      value={formData.password}
                      onChange={handleChange}
                      placeholder={t.passwordPlaceholder}
                      className="w-full pl-10 pr-10 py-2.5 bg-input-background border border-border rounded-lg outline-none focus:ring-2 focus:ring-primary/50 transition-all"
                      required
                      minLength={8}
                    />
                    <button
                      type="button"
                      onClick={() => setShowPassword(!showPassword)}
                      className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground transition-colors"
                    >
                      {showPassword ? (
                        <EyeOff className="w-4 h-4" />
                      ) : (
                        <Eye className="w-4 h-4" />
                      )}
                    </button>
                  </div>
                </div>

                <div>
                  <label className="block text-sm mb-2">{t.confirmPassword}</label>
                  <div className="relative">
                    <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
                    <input
                      type={showPassword ? 'text' : 'password'}
                      name="confirmPassword"
                      value={formData.confirmPassword}
                      onChange={handleChange}
                      placeholder={t.confirmPasswordPlaceholder}
                      className="w-full pl-10 pr-4 py-2.5 bg-input-background border border-border rounded-lg outline-none focus:ring-2 focus:ring-primary/50 transition-all"
                      required
                      minLength={8}
                    />
                  </div>
                </div>
              </div>

              <button
                type="submit"
                className="w-full bg-primary text-primary-foreground py-3 rounded-lg font-medium hover:bg-primary/90 transition-colors mt-6"
              >
                {t.continueButton}
              </button>
            </form>
          ) : (
            <form onSubmit={handleStep2Submit} className="space-y-4">
              <h3 className="font-medium mb-4">{t.step2Title}</h3>

              <div>
                <label className="block text-sm mb-2">{t.university}</label>
                <div className="relative">
                  <GraduationCap className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
                  <select
                    name="university"
                    value={formData.university}
                    onChange={handleChange}
                    className="w-full pl-10 pr-4 py-2.5 bg-input-background border border-border rounded-lg outline-none focus:ring-2 focus:ring-primary/50 transition-all"
                    required
                  >
                    <option value="">{t.universityPlaceholder}</option>
                    {universities.map((uni) => (
                      <option key={uni} value={uni}>
                        {uni}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="grid sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm mb-2">{t.studentId}</label>
                  <input
                    type="text"
                    name="studentId"
                    value={formData.studentId}
                    onChange={handleChange}
                    placeholder={t.studentIdPlaceholder}
                    className="w-full px-4 py-2.5 bg-input-background border border-border rounded-lg outline-none focus:ring-2 focus:ring-primary/50 transition-all"
                    required
                  />
                </div>

                <div>
                  <label className="block text-sm mb-2">{t.cin}</label>
                  <input
                    type="text"
                    name="cin"
                    value={formData.cin}
                    onChange={handleChange}
                    placeholder={t.cinPlaceholder}
                    className="w-full px-4 py-2.5 bg-input-background border border-border rounded-lg outline-none focus:ring-2 focus:ring-primary/50 transition-all"
                    required
                  />
                </div>
              </div>

              <div className="grid sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm mb-2">{t.uploadStudentCard}</label>
                  <label className="flex items-center justify-center gap-2 w-full px-4 py-8 bg-input-background border-2 border-dashed border-border rounded-lg cursor-pointer hover:bg-muted transition-colors">
                    <Upload className="w-5 h-5 text-muted-foreground" />
                    <span className="text-sm text-muted-foreground">Upload</span>
                    <input type="file" className="hidden" accept="image/*" required />
                  </label>
                </div>

                <div>
                  <label className="block text-sm mb-2">{t.uploadCIN}</label>
                  <label className="flex items-center justify-center gap-2 w-full px-4 py-8 bg-input-background border-2 border-dashed border-border rounded-lg cursor-pointer hover:bg-muted transition-colors">
                    <Upload className="w-5 h-5 text-muted-foreground" />
                    <span className="text-sm text-muted-foreground">Upload</span>
                    <input type="file" className="hidden" accept="image/*" required />
                  </label>
                </div>
              </div>

              <div className="bg-primary/5 border border-primary/20 rounded-lg p-4">
                <p className="text-sm font-medium text-primary mb-1">{t.verification}</p>
                <p className="text-xs text-muted-foreground">{t.verificationText}</p>
              </div>

              <div className="flex gap-3 mt-6">
                <button
                  type="button"
                  onClick={() => setStep(1)}
                  className="flex-1 border border-border py-3 rounded-lg font-medium hover:bg-muted transition-colors"
                >
                  {t.backButton}
                </button>
                <button
                  type="submit"
                  className="flex-1 bg-primary text-primary-foreground py-3 rounded-lg font-medium hover:bg-primary/90 transition-colors"
                >
                  {t.signupButton}
                </button>
              </div>
            </form>
          )}

          <p className="text-center text-sm text-muted-foreground mt-6">
            {t.alreadyAccount}{' '}
            <Link to="/login" className="text-primary font-medium hover:underline">
              {t.loginLink}
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
