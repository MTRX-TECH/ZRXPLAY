import React from "react";
import { Link } from "react-router-dom";
import { BrandLogo } from "../components/BrandLogo";
import { Button } from "../components/ui/Button";
import { useAuth } from "../state/AuthContext";

export function PublicLayout({ children }: { children: React.ReactNode }) {
  const { user } = useAuth();

  return (
    <div className="min-h-screen flex flex-col bg-slate-50">
      <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-2 px-3 py-3 sm:px-6">
          <Link to="/">
            <BrandLogo />
          </Link>
          <nav className="flex flex-wrap items-center gap-1.5 sm:gap-3">
            <Link to="/about" className="text-xs sm:text-sm font-semibold text-slate-600 hover:text-slate-900 px-1.5 sm:px-2">
              About
            </Link>
            <Link to="/join">
              <Button variant="secondary" size="sm">
                Join PIN
              </Button>
            </Link>
            {user ? (
              <Link to={user.role === "super_admin" ? "/admin" : "/host"}>
                <Button size="sm">
                  {user.role === "super_admin" ? "Admin" : "Dashboard"}
                </Button>
              </Link>
            ) : (
              <>
                <Link to="/login">
                  <Button variant="ghost" size="sm">
                    Sign In
                  </Button>
                </Link>
                <Link to="/register">
                  <Button size="sm">Get Started</Button>
                </Link>
              </>
            )}
          </nav>
        </div>
      </header>

      <main className="flex-1">{children}</main>

      <footer className="border-t border-slate-200 bg-white py-6">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-2 px-4 text-xs text-slate-500 sm:flex-row sm:px-6">
          <span>ZRXPLAY — HOST. PLAY. COMPETE.</span>
          <div className="flex items-center gap-4">
            <Link to="/about" className="hover:text-slate-900 font-medium">
              About
            </Link>
            <span>Developed by MARAPATHRAN V • MTRX TECH</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
