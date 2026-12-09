import React from 'react';
import { Radio } from 'lucide-react';

export default function Footer() {
  return (
    <footer className="border-t border-slate-800 bg-slate-950 text-slate-400 py-5 px-4 sm:px-6 lg:px-8 mt-12">
      <div className="max-w-7xl mx-auto flex flex-col md:flex-row justify-between items-center space-y-2 md:space-y-0 text-xs">
        <div className="flex items-center space-x-2">
          <Radio className="w-4 h-4 text-cyan-400" />
          <span className="font-semibold text-slate-300">
            Real-Time Radio Advertisement Detection and Intelligent Frequency Switching System
          </span>
        </div>
        <div className="text-slate-500 font-mono">
          Final Year Engineering Project
        </div>
      </div>
    </footer>
  );
}
