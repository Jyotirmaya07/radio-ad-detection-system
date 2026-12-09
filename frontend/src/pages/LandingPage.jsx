import React from 'react';
import { NavLink } from 'react-router-dom';
import { Radio, Activity, Shuffle, RotateCcw, ArrowRight, ArrowDown } from 'lucide-react';

export default function LandingPage() {
  const workflowCards = [
    {
      step: 1,
      title: "Primary Radio Station",
      description: "User listens to a selected radio station.",
      icon: Radio,
      color: "text-cyan-400"
    },
    {
      step: 2,
      title: "Advertisement Detection",
      description: "Audio is continuously monitored to detect advertisements and promotional jingles.",
      icon: Activity,
      color: "text-amber-400"
    },
    {
      step: 3,
      title: "Intelligent Frequency Switching",
      description: "The system switches to the most suitable alternative station.",
      icon: Shuffle,
      color: "text-blue-400"
    },
    {
      step: 4,
      title: "Automatic Return",
      description: "The system returns to the original station after the advertisement ends.",
      icon: RotateCcw,
      color: "text-emerald-400"
    }
  ];

  return (
    <div className="space-y-12 pb-12">
      
      {/* Header / Hero Section */}
      <section className="pt-4 pb-2 text-center space-y-4">
        <div className="inline-block px-3 py-1 rounded bg-slate-900 border border-slate-800 text-slate-300 text-xs font-mono">
          Final Year Engineering Project
        </div>

        <h1 className="text-2xl sm:text-4xl font-bold text-white tracking-tight max-w-4xl mx-auto leading-tight">
          Real-Time Radio Advertisement Detection and Intelligent Frequency Switching System
        </h1>

        <p className="text-sm text-slate-300 max-w-3xl mx-auto leading-relaxed">
          A Final Year Project for Intelligent Detection of Radio Advertisements and Automatic Frequency Switching.
        </p>

        <div className="flex flex-col sm:flex-row items-center justify-center gap-3 pt-2">
          <NavLink
            to="/dashboard"
            className="w-full sm:w-auto px-5 py-2.5 rounded bg-cyan-600 hover:bg-cyan-500 text-white font-medium text-xs flex items-center justify-center gap-2 transition-colors"
          >
            Open System Dashboard <ArrowRight className="w-4 h-4" />
          </NavLink>
          <NavLink
            to="/dataset-builder"
            className="w-full sm:w-auto px-5 py-2.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-200 font-medium text-xs flex items-center justify-center gap-2 border border-slate-700 transition-colors"
          >
            Open Dataset Builder
          </NavLink>
        </div>
      </section>

      {/* Four Workflow Cards */}
      <section className="space-y-4">
        <h2 className="text-base font-bold text-white border-b border-slate-800 pb-2">
          System Workflow Modules
        </h2>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {workflowCards.map((card) => (
            <div key={card.step} className="bg-slate-900/80 rounded-lg p-4 border border-slate-800 space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-mono text-slate-500 uppercase">Module 0{card.step}</span>
                <card.icon className={`w-5 h-5 ${card.color}`} />
              </div>
              <h3 className="text-sm font-bold text-white">{card.title}</h3>
              <p className="text-xs text-slate-400 leading-relaxed">{card.description}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Simple Sequential Workflow Diagram */}
      <section className="bg-slate-900/80 rounded-xl p-6 border border-slate-800 space-y-4">
        <h2 className="text-base font-bold text-white border-b border-slate-800 pb-2">
          Sequential Workflow Architecture
        </h2>

        <div className="flex flex-col md:flex-row items-center justify-center gap-3 text-center font-mono text-xs text-slate-300 py-4">
          <div className="p-3 bg-slate-950 rounded border border-slate-800 min-w-[140px]">
            <span className="text-cyan-400 font-bold block">Primary Station</span>
          </div>
          
          <ArrowRight className="hidden md:block w-4 h-4 text-slate-500" />
          <ArrowDown className="md:hidden w-4 h-4 text-slate-500" />

          <div className="p-3 bg-slate-950 rounded border border-slate-800 min-w-[170px]">
            <span className="text-amber-400 font-bold block">Advertisement Detected</span>
          </div>

          <ArrowRight className="hidden md:block w-4 h-4 text-slate-500" />
          <ArrowDown className="md:hidden w-4 h-4 text-slate-500" />

          <div className="p-3 bg-slate-950 rounded border border-slate-800 min-w-[120px]">
            <span className="text-blue-400 font-bold block">Switch</span>
          </div>

          <ArrowRight className="hidden md:block w-4 h-4 text-slate-500" />
          <ArrowDown className="md:hidden w-4 h-4 text-slate-500" />

          <div className="p-3 bg-slate-950 rounded border border-slate-800 min-w-[170px]">
            <span className="text-purple-400 font-bold block">Monitor Original Station</span>
          </div>

          <ArrowRight className="hidden md:block w-4 h-4 text-slate-500" />
          <ArrowDown className="md:hidden w-4 h-4 text-slate-500" />

          <div className="p-3 bg-slate-950 rounded border border-slate-800 min-w-[150px]">
            <span className="text-amber-400 font-bold block">Advertisement Ends</span>
          </div>

          <ArrowRight className="hidden md:block w-4 h-4 text-slate-500" />
          <ArrowDown className="md:hidden w-4 h-4 text-slate-500" />

          <div className="p-3 bg-slate-950 rounded border border-slate-800 min-w-[120px]">
            <span className="text-emerald-400 font-bold block">Return</span>
          </div>
        </div>
      </section>

    </div>
  );
}
