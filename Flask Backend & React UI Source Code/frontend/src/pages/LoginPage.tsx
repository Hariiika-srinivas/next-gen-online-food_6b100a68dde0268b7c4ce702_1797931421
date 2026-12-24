import { useState } from 'react';
import type { FormEvent } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { extractErrorMessage } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { Navbar } from '../components/ui/Navbar';
import { Footer } from '../components/ui/Footer';

const DEMO_ACCOUNTS = [
  { label: 'Customer Demo', email: 'customer@demo.local', role: 'CUSTOMER' },
  { label: 'Restaurant Demo', email: 'restaurant@demo.local', role: 'RESTAURANT' },
  { label: 'Delivery Demo', email: 'delivery@demo.local', role: 'DELIVERY_PARTNER' },
];

export function LoginPage() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const { login, homePathForRole } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const location = useLocation();
  const from = (location.state as { from?: string } | null)?.from;

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const user = await login(email.trim(), password);
      showToast(`Signed in as ${user.fullName}`, 'success');
      navigate(from && from !== '/login' ? from : homePathForRole(user.role), { replace: true });
    } catch (err) {
      setError(extractErrorMessage(err, 'Invalid email or password.'));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="flex min-h-screen flex-col bg-[#FAF8F4]">
      <Navbar />
      <main className="mx-auto flex w-full max-w-md flex-1 flex-col justify-center px-6 py-14">
        <div className="rounded-2xl border border-stone-200 bg-white p-8 shadow-xs">
          <h1 className="font-display text-3xl font-bold tracking-tight text-[#1A1918]">
            Sign in
          </h1>
          <p className="mt-1.5 text-sm text-stone-600">
            Access your customer orders, restaurant kitchen, or delivery dashboard.
          </p>

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div>
              <label htmlFor="login-email" className="mb-1 block text-xs font-medium text-stone-700">
                Email address
              </label>
              <input
                id="login-email"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                className="w-full rounded-lg border border-stone-300 px-3.5 py-2.5 text-sm focus:border-[#EA580C] focus:outline-none focus:ring-1 focus:ring-[#EA580C]"
              />
            </div>

            <div>
              <label htmlFor="login-password" className="mb-1 block text-xs font-medium text-stone-700">
                Password
              </label>
              <input
                id="login-password"
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter your password"
                className="w-full rounded-lg border border-stone-300 px-3.5 py-2.5 text-sm focus:border-[#EA580C] focus:outline-none focus:ring-1 focus:ring-[#EA580C]"
              />
            </div>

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
              {submitting ? 'Signing in...' : 'Sign In'}
            </button>
          </form>

          <div className="mt-6 border-t border-stone-200 pt-5">
            <p className="text-xs font-medium text-stone-600">
              Seeded local development accounts (when <span className="font-mono">SEED_DEMO_DATA=true</span>):
            </p>
            <div className="mt-3 space-y-2">
              {DEMO_ACCOUNTS.map((acct) => (
                <button
                  key={acct.email}
                  type="button"
                  onClick={() => setEmail(acct.email)}
                  className="flex w-full items-center justify-between rounded-lg border border-stone-200 px-3 py-2 text-left text-xs transition-colors hover:border-[#EA580C] hover:bg-orange-50/40"
                >
                  <span className="font-medium text-[#1A1918]">{acct.label}</span>
                  <span className="font-mono text-stone-500">{acct.email}</span>
                </button>
              ))}
            </div>
            <p className="mt-2.5 text-xs text-stone-500">
              Default local dev password: <span className="font-mono text-stone-700">DemoPass@2026</span> (configurable via <span className="font-mono">DEMO_USER_PASSWORD</span>).
            </p>
          </div>

          <p className="mt-6 text-center text-xs text-stone-600">
            New to SpiceRoute?{' '}
            <Link to="/register" className="font-semibold text-[#C2410C] hover:text-[#9A3412]">
              Create an account
            </Link>
          </p>
        </div>
      </main>
      <Footer />
    </div>
  );
}
