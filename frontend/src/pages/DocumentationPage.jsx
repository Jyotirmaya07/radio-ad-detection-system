import React from 'react';
import { BookOpen, Server, Info, Database } from 'lucide-react';

export default function DocumentationPage() {
  return (
    <div className="space-y-8 pb-12">
      
      {/* Header */}
      <div className="border-b border-slate-800 pb-4">
        <h1 className="text-2xl font-bold text-white">Documentation</h1>
        <p className="text-xs text-slate-400 mt-1">
          Project setup, dataset builder specification, and API details.
        </p>
      </div>

      {/* REQUIRED STATUS NOTE */}
      <div className="bg-cyan-950/30 border border-cyan-500/30 rounded-xl p-4 flex items-start gap-3 text-slate-300">
        <Info className="w-5 h-5 text-cyan-400 shrink-0 mt-0.5" />
        <div className="text-xs space-y-1">
          <span className="font-semibold text-cyan-300">Project Status</span>
          <p className="text-slate-300">
            The included Dataset Builder supports manual collection and annotation. The advertisement-detection model has not yet been trained.
          </p>
        </div>
      </div>

      {/* Dataset Builder API Endpoints */}
      <div className="bg-slate-900/80 rounded-xl p-5 border border-slate-800 space-y-3">
        <h2 className="text-base font-bold text-white flex items-center gap-2">
          <Database className="w-4 h-4 text-cyan-400" /> Dataset Builder API Endpoints
        </h2>
        <div className="space-y-2 text-xs font-mono">
          <div className="p-2.5 bg-slate-950 rounded border border-slate-800 flex justify-between">
            <span className="text-emerald-400 font-bold">POST /api/dataset/upload</span>
            <span className="text-slate-400">Upload audio (wav, mp3, m4a, ogg)</span>
          </div>
          <div className="p-2.5 bg-slate-950 rounded border border-slate-800 flex justify-between">
            <span className="text-blue-400 font-bold">POST /api/dataset/split</span>
            <span className="text-slate-400">Generate 16kHz mono WAV clips</span>
          </div>
          <div className="p-2.5 bg-slate-950 rounded border border-slate-800 flex justify-between">
            <span className="text-purple-400 font-bold">POST /api/dataset/clips/{'{clip_id}'}/label</span>
            <span className="text-slate-400">Label clip & move to class folder</span>
          </div>
          <div className="p-2.5 bg-slate-950 rounded border border-slate-800 flex justify-between">
            <span className="text-amber-400 font-bold">POST /api/dataset/assign-splits</span>
            <span className="text-slate-400">Assign train/val/test split (leakage-free)</span>
          </div>
        </div>
      </div>

    </div>
  );
}
