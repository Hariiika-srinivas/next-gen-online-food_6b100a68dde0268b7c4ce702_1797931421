import { Link } from 'react-router-dom';

export function Footer() {
  return (
    <footer className="border-t border-stone-200 bg-white">
      <div className="mx-auto flex max-w-7xl flex-col items-start justify-between gap-6 px-6 py-10 md:flex-row md:items-center">
        <div>
          <p className="font-display text-lg font-bold text-[#1C1917]">SpiceRoute</p>
          <p className="mt-1 text-xs text-stone-500">
            Regional Indian &amp; global food delivery platform · Milestone 1 (Flask + SQLite + React)
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-6 text-xs font-medium text-stone-600">
          <Link to="/" className="hover:text-[#1C1917]">
            Discover
          </Link>
          <Link to="/customer?region=North%20Indian" className="hover:text-[#1C1917]">
            North Indian
          </Link>
          <Link to="/customer?region=South%20Indian" className="hover:text-[#1C1917]">
            South Indian
          </Link>
          <Link to="/customer?region=East%20Indian" className="hover:text-[#1C1917]">
            East Indian
          </Link>
          <Link to="/customer?region=West%20Indian" className="hover:text-[#1C1917]">
            West Indian
          </Link>
          <Link to="/restaurant" className="hover:text-[#1C1917]">
            Restaurant Portal
          </Link>
          <Link to="/delivery" className="hover:text-[#1C1917]">
            Delivery Partner
          </Link>
        </div>
      </div>
    </footer>
  );
}
