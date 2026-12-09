import React from 'react';
import { Layers, Radio, Scissors, Cpu, BarChart3, Shuffle, RadioTower, RotateCcw, Database, FileText } from 'lucide-react';

export default function ArchitecturePage() {
  const modules = [
    {
      num: "01",
      name: "Radio Input Module",
      desc: "Captures live audio feeds from primary and secondary radio channels.",
      icon: Radio
    },
    {
      num: "02",
      name: "Audio Segmentation",
      desc: "Splits continuous audio into uniform 8-second frame windows for feature computation.",
      icon: Scissors
    },
    {
      num: "03",
      name: "Feature Extraction",
      desc: "Computes Mel-frequency cepstral coefficients (MFCC) and spectrogram acoustic features.",
      icon: BarChart3
    },
    {
      num: "04",
      name: "Advertisement & Jingle Detection",
      desc: "Classifies frame segments into advertisement, promotional jingle, song, speech, or news.",
      icon: Cpu
    },
    {
      num: "05",
      name: "Alternative Station Ranking",
      desc: "Evaluates active candidate stations and ranks ad-free channels by genre similarity.",
      icon: BarChart3
    },
    {
      num: "06",
      name: "Automatic Frequency Switching",
      desc: "Triggers seamless audio output switching to the selected alternative station.",
      icon: Shuffle
    },
    {
      num: "07",
      name: "Original Station Monitoring",
      desc: "Keeps a continuous background audio buffer pipeline for the primary station.",
      icon: RadioTower
    },
    {
      num: "08",
      name: "Automatic Return",
      desc: "Detects the conclusion of the commercial break and restores primary station playback.",
      icon: RotateCcw
    },
    {
      num: "09",
      name: "Dataset Collection",
      desc: "Ingests raw 44.1kHz WAV radio captures and normalizes them into 16kHz mono dataset clips.",
      icon: Database
    },
    {
      num: "10",
      name: "Metadata Generation",
      desc: "Maintains master metadata.csv index with multiclass labels, binary targets, and split tags.",
      icon: FileText
    }
  ];

  return (
    <div className="space-y-8 pb-12">
      
      {/* Header */}
      <div className="border-b border-slate-800 pb-4">
        <h1 className="text-xl font-bold text-white">System Architecture</h1>
        <p className="text-xs text-slate-400 mt-1">
          Modular Functional Blueprint of the Radio Advertisement Detection & Frequency Switcher System.
        </p>
      </div>

      {/* Engineering Module Grid */}
      <div className="bg-slate-900/80 rounded-xl p-6 border border-slate-800 space-y-6">
        <h2 className="text-sm font-bold text-white flex items-center gap-2 uppercase font-mono">
          <Layers className="w-4 h-4 text-cyan-400" /> Functional Modules Overview
        </h2>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
          {modules.map((m) => (
            <div key={m.num} className="p-4 rounded-lg bg-slate-950/70 border border-slate-800 space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-mono text-cyan-400 font-bold">Module {m.num}</span>
                <m.icon className="w-4 h-4 text-slate-400" />
              </div>
              <h3 className="text-xs font-bold text-white leading-snug">{m.name}</h3>
              <p className="text-[11px] text-slate-400 leading-relaxed">{m.desc}</p>
            </div>
          ))}
        </div>
      </div>

    </div>
  );
}
