import { useState } from 'react';
import type { FormEvent } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { extractErrorMessage } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { Navbar } from '../components/ui/Navbar';
import { Footer } from '../components/ui/Footer';
import type { UserRole } from '../types';

const ROLE_OPTIONS: Array<{ value: UserRole; label: string }> = [
  { value: 'CUSTOMER', label: 'Customer' },
  { value: 'RESTAURANT', label: 'Restaurant' },
  { value: 'DELIVERY_PARTNER', label: 'Delivery Partner' },
];

export function RegisterPage() {
  const [searchParams] = useSearchParams();
  const initialRole = searchParams.get('role');
  const validInitial: UserRole =
    initialRole === 'RESTAURANT' || initialRole === 'DELIVERY_PARTNER' ? initialRole : 'CUSTOMER';

  const [role, setRole] = useState<UserRole>(validInitial);
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [phone, setPhone] = useState('');
  const [address, setAddress] = useState('');
  const [restaurantName, setRestaurantName] = useState('');
  const [cuisine, setCuisine] = useState('North Indian');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const { register, homePathForRole } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    if (password.length < 8) {
      setError('Password must be at least 8 characters long.');
      return;
    }
    setSubmitting(true);
    try {
      const user = await register({
        fullName: fullName.trim(),
        email: email.trim(),
        password,
        role,
        phone: phone.trim(),
        address: address.trim(),
        restaurantName: role === 'RESTAURANT' ? restaurantName.trim() : undefined,
        cuisine: role === 'RESTAURANT' ? cuisine.trim() : undefined,
      });
      showToast('Account created successfully', 'success');
      navigate(homePathForRole(user.role), { replace: true });
    } catch (err) {
      setError(extractErrorMessage(err, 'Could not complete registration.'));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="flex min-h-screen flex-col bg-[#FAF8F4]">
      <Navbar />
      <main className="mx-auto flex w-full max-w-lg flex-1 flex-col justify-center px-6 py-12">
        <div className="rounded-2xl border border-stone-200 bg-white p-8 shadow-xs">
          <h1 className="font-display text-3xl font-bold tracking-tight text-[#1A1918]">
            Create your account
          </h1>
          <p className="mt-1.5 text-sm text-stone-600">
            Choose a role to open the right workspace for ordering, kitchen ops, or deliveries.
          </p>

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div>
              <span className="mb-1.5 block text-xs font-medium text-stone-700">Account Role</span>
              <div className="grid grid-cols-3 gap-1 rounded-lg bg-stone-100 p-1">
                {ROLE_OPTIONS.map((opt) => (
                  <button
                    key={opt.value}
                    type="button"
                    onClick={() => setRole(opt.value)}
                    className={`rounded-md px-2 py-2 text-xs font-medium transition-colors whitespace-nowrap ${
                      role === opt.value
                        ? 'bg-white text-[#1A1918] shadow-xs'
                        : 'text-stone-600 hover:text-[#1A1918]'
                    }`}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="reg-name" className="mb-1 block text-xs font-medium text-stone-700">
                  Full Name
                </label>
                <input
                  id="reg-name"
                  type="text"
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Priya Nair"
                  className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm focus:border-[#EA580C] focus:outline-none focus:ring-1 focus:ring-[#EA580C]"
                />
              </div>
              <div>
                <label htmlFor="reg-phone" className="mb-1 block text-xs font-medium text-stone-700">
                  Phone Number
                </label>
                <input
                  id="reg-phone"
                  type="tel"
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  placeholder="+91 98765 43210"
                  className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm focus:border-[#EA580C] focus:outline-none focus:ring-1 focus:ring-[#EA580C]"
                />
              </div>
            </div>

            <div>
              <label htmlFor="reg-email" className="mb-1 block text-xs font-medium text-stone-700">
                Email Address
              </label>
              <input
                id="reg-email"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="priya@example.com"
                className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm focus:border-[#EA580C] focus:outline-none focus:ring-1 focus:ring-[#EA580C]"
              />
            </div>

            <div>
              <label htmlFor="reg-password" className="mb-1 block text-xs font-medium text-stone-700">
                Password (min. 8 characters)
              </label>
              <input
                id="reg-password"
                type="password"
                required
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Choose a strong password"
                className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm focus:border-[#EA580C] focus:outline-none focus:ring-1 focus:ring-[#EA580C]"
              />
            </div>

            <div>
              <label htmlFor="reg-address" className="mb-1 block text-xs font-medium text-stone-700">
                {role === 'RESTAURANT' ? 'Restaurant Address' : 'Address'}
              </label>
              <input
                id="reg-address"
                type="text"
                value={address}
                onChange={(e) => setAddress(e.target.value)}
                placeholder="Street, neighborhood, city"
                className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm focus:border-[#EA580C] focus:outline-none focus:ring-1 focus:ring-[#EA580C]"
              />
            </div>

            {role === 'RESTAURANT' && (
              <div className="grid grid-cols-1 gap-4 border-t border-stone-200 pt-4 sm:grid-cols-2">
                <div>
                  <label htmlFor="reg-rest-name" className="mb-1 block text-xs font-medium text-stone-700">
                    Restaurant Name
                  </label>
                  <input
                    id="reg-rest-name"
                    type="text"
                    required
                    value={restaurantName}
                    onChange={(e) => setRestaurantName(e.target.value)}
                    placeholder="Saffron Kitchen"
                    className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm focus:border-[#EA580C] focus:outline-none focus:ring-1 focus:ring-[#EA580C]"
                  />
                </div>
                <div>
                  <label htmlFor="reg-cuisine" className="mb-1 block text-xs font-medium text-stone-700">
                    Cuisine Type
                  </label>
                  <input
                    id="reg-cuisine"
                    type="text"
                    value={cuisine}
                    onChange={(e) => setCuisine(e.target.value)}
                    placeholder="North Indian, South Indian, Korean"
                    className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm focus:border-[#EA580C] focus:outline-none focus:ring-1 focus:ring-[#EA580C]"
                  />
                </div>
              </div>
            )}

            {error && (
              <p className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-800">
                {error}
              </p>
            )}

            <button
              type="submit"
              disabled={submitting}
              className="w-full rounded-lg bg-[#C2410C] px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-[#9A3412] disabled:opacity-60"
            >
              {submitting ? 'Creating Account...' : 'Create Account'}
            </button>
          </form>

          <p className="mt-6 text-center text-xs text-stone-600">
            Already have an account?{' '}
            <Link to="/login" className="font-semibold text-[#C2410C] hover:text-[#9A3412]">
              Sign in
            </Link>
          </p>
        </div>
      </main>
      <Footer />
    </div>
  );
}
