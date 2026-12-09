import React, { useState } from 'react';
import { NavLink } from 'react-router-dom';
import { Radio, Menu, X } from 'lucide-react';

export default function Navbar() {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const navItems = [
    { name: 'Home', path: '/' },
    { name: 'Auto Classifier & Timeline', path: '/classifier-timeline' },
    { name: 'Frequency Switcher', path: '/dashboard' },
    { name: 'Dataset Review', path: '/dataset-builder' },
    { name: 'Architecture', path: '/architecture' },
    { name: 'Documentation', path: '/documentation' },
    { name: 'About', path: '/about' },
  ];

  return (
    <nav className="sticky top-0 z-50 border-b border-white/[0.07] bg-[#191a20]/90 backdrop-blur-2xl">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-14">
          
          {/* Logo & Title */}
          <NavLink to="/" className="flex items-center gap-3">
            <div className="relative flex h-10 w-10 items-center justify-center rounded-xl border border-cyan-400/20 bg-gradient-to-br from-cyan-500/15 via-sky-500/10 to-slate-900 shadow-[0_0_28px_rgba(34,211,238,0.12)]">
              <div className="absolute inset-0 rounded-xl bg-[radial-gradient(circle_at_top,rgba(34,211,238,0.18),transparent_60%)]" />

              <Radio className="relative z-10 h-4 w-4 text-[#9a566d]" />
            </div>

            <div className="leading-tight">
              <div className="text-[15px] font-semibold tracking-tight text-white">
                Radio Intelligence System
              </div>

               <div className="hidden md:block text-[9px] font-medium uppercase tracking-[0.18em] text-[#899caf]">
                Autonomous FM Switching
              </div>
            </div>
          </NavLink>

          {/* Desktop Navigation */}
          <div className="hidden items-center gap-1 md:flex">
  {navItems.map((item) => (
    <NavLink
      key={item.name}
      to={item.path}
      className={({ isActive }) =>
        `group relative rounded-xl px-3.5 py-2 text-[12px] font-medium transition-all duration-200 ${
          isActive
            ? 'bg-[#722f47]/20 text-[#f3efe9] ring-1 ring-inset ring-[#9a566d]/20'
            : 'text-slate-400 hover:bg-white/[0.035] hover:text-slate-100'
        }`
      }
    >
      {({ isActive }) => (
        <>
          {item.name}

          {isActive && (
            <span className="absolute inset-x-3 -bottom-[17px] h-[2px] rounded-full bg-gradient-to-r from-transparent via-[#9a566d] to-transparent shadow-[0_0_10px_rgba(114,47,71,0.45)]" />
          )}
        </>
      )}
    </NavLink>
  ))}
</div>

          {/* Mobile Menu Toggle */}
          <div className="md:hidden">
            <button
              onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
              className="p-1.5 rounded text-slate-400 hover:text-white hover:bg-slate-800"
            >
              {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
            </button>
          </div>
        </div>
      </div>

      {/* Mobile Navigation Drawer */}
      {mobileMenuOpen && (
        <div className="md:hidden bg-slate-950 border-t border-slate-800 px-4 py-3 space-y-1">
          {navItems.map((item) => (
            <NavLink
              key={item.name}
              to={item.path}
              onClick={() => setMobileMenuOpen(false)}
              className={({ isActive }) =>
                `block px-3 py-2 rounded text-xs font-medium ${
                  isActive
                    ? 'bg-slate-800 text-cyan-400 border border-slate-700'
                    : 'text-slate-300 hover:text-white hover:bg-slate-900'
                }`
              }
            >
              {item.name}
            </NavLink>
          ))}
        </div>
      )}
    </nav>
  );
}
