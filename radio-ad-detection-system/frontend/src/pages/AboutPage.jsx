import React from 'react';
import { Info, GraduationCap, Code, UserCheck, Users, Clock } from 'lucide-react';

export default function AboutPage() {
  return (
    <div className="space-y-6 pb-12">
      
      {/* Header */}
      <div className="border-b border-slate-800 pb-4">
        <h1 className="text-xl font-bold text-white">About the Project</h1>
        <p className="text-xs text-slate-400 mt-0.5">Final Year Engineering Capstone Specification</p>
      </div>

      {/* Grid Information */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        
        {/* Project Objective */}
        <div className="bg-slate-900/80 rounded-lg p-5 border border-slate-800 space-y-2">
          <div className="flex items-center gap-2 text-cyan-400 font-bold text-xs uppercase tracking-wider font-mono">
            <GraduationCap className="w-4 h-4" /> Project Objective
          </div>
          <p className="text-xs text-slate-300 leading-relaxed">
            The objective of this project is to develop an automated frequency switching system for broadcast radio listeners. The system continuously analyzes radio audio streams, detects advertisements and promotional jingles, switches playback to an ad-free alternative channel, and automatically returns to the original station when normal broadcasting resumes.
          </p>
        </div>

        {/* Current Development Phase */}
        <div className="bg-slate-900/80 rounded-lg p-5 border border-slate-800 space-y-2">
          <div className="flex items-center gap-2 text-amber-400 font-bold text-xs uppercase tracking-wider font-mono">
            <Clock className="w-4 h-4" /> Current Development Phase
          </div>
          <div className="text-sm font-bold text-white">Phase 2.1: Dataset Collection & Engineering</div>
          <p className="text-xs text-slate-400 leading-relaxed">
            Currently implementing 44.1kHz WAV input audio ingestion, 16kHz mono 8-second audio clip normalization, manual multiclass annotation, and metadata split generation.
          </p>
        </div>

        {/* Technology Stack */}
        <div className="bg-slate-900/80 rounded-lg p-5 border border-slate-800 space-y-2">
          <div className="flex items-center gap-2 text-emerald-400 font-bold text-xs uppercase tracking-wider font-mono">
            <Code className="w-4 h-4" /> Technology Stack
          </div>
          <ul className="text-xs text-slate-300 space-y-1 list-disc list-inside font-mono">
            <li><strong>Frontend:</strong> React 18, Vite, Tailwind CSS</li>
            <li><strong>Backend:</strong> Python 3.11, FastAPI</li>
            <li><strong>Database & Files:</strong> SQLite, CSV Metadata Storage</li>
            <li><strong>Audio Processing:</strong> Librosa, Soundfile, PyDub</li>
          </ul>
        </div>

        {/* Academic Supervision & Team */}
        <div className="bg-slate-900/80 rounded-lg p-5 border border-slate-800 space-y-3">
          <div className="flex items-center gap-2 text-purple-400 font-bold text-xs uppercase tracking-wider font-mono">
            <UserCheck className="w-4 h-4" /> Academic Supervision & Team
          </div>
          <div className="space-y-2 text-xs">
            <div>
              <span className="text-slate-400 font-mono block text-[11px]">PROJECT SUPERVISOR:</span>
              <span className="text-white font-semibold">Department Faculty Supervisor</span>
            </div>
            <div>
              <span className="text-slate-400 font-mono block text-[11px]">TEAM MEMBERS:</span>
              <span className="text-slate-300">Final Year Engineering Student Team</span>
            </div>
          </div>
        </div>

      </div>

    </div>
  );
}
