import React, { useState, useEffect } from 'react';
import { 
  FileAudio, 
  Play, 
  CheckCircle, 
  AlertTriangle, 
  Edit3, 
  Activity, 
  Clock, 
  Volume2,
  Sliders,
  Cpu,
  Database,
  Layers,
  X,
  Info
} from 'lucide-react';

const API_BASE = 'http://localhost:8000/api/classifier';

export default function ClassifierTimelinePage() {
  const [file, setFile] = useState(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [windowDuration, setWindowDuration] = useState(4.0);
  const [stepSize, setStepSize] = useState(2.0);
  const [confidenceThreshold, setConfidenceThreshold] = useState(70.0);
  
  const [analysisResults, setAnalysisResults] = useState(null);
  const [errorMessage, setErrorMessage] = useState(null);
  const [isDemoMode, setIsDemoMode] = useState(false);

  // Backend model technical info state
  const [modelInfo, setModelInfo] = useState(null);

  // Active segment correction state
  const [editingSegment, setEditingSegment] = useState(null);
  const [correctionLabel, setCorrectionLabel] = useState('music_song');
  const [correctionNotes, setCorrectionNotes] = useState('');
  const [isSubmittingCorrection, setIsSubmittingCorrection] = useState(false);
  const [correctionSuccessMsg, setCorrectionSuccessMsg] = useState(null);

  useEffect(() => {
    fetch(`${API_BASE}/model-info`)
      .then(res => res.json())
      .then(data => setModelInfo(data))
      .catch(err => console.error("Failed to load model info:", err));
  }, []);

  const handleFileUpload = async (e) => {
    e.preventDefault();
    if (!file) return;

    setIsAnalyzing(true);
    setErrorMessage(null);
    setAnalysisResults(null);
    setIsDemoMode(false);

    const formData = new FormData();
    formData.append('file', file);
    formData.append('window_duration', windowDuration);
    formData.append('step_size', stepSize);
    formData.append('confidence_threshold', confidenceThreshold);

    try {
      const res = await fetch(`${API_BASE}/analyze-file`, {
        method: 'POST',
        body: formData,
      });

      const data = await res.json();
      if (res.ok) {
        setAnalysisResults(data);
      } else {
        setErrorMessage(data.detail || 'Analysis failed.');
      }
    } catch (err) {
      setErrorMessage('Error performing audio classification: ' + err.message);
    } finally {
      setIsAnalyzing(false);
    }
  };

  const handleDemoAnalysis = async () => {
    setIsAnalyzing(true);
    setErrorMessage(null);
    setAnalysisResults(null);
    setIsDemoMode(true);

    setTimeout(() => {
      setAnalysisResults({
        filename: "DEMO DATA — radio_mirchi_continuous_capture.wav",
        upload_filename: "radio_mirchi_continuous_capture.wav",
        total_duration_seconds: 180.0,
        total_windows_analyzed: 88,
        model_used: "RandomForestClassifier (Scikit-Learn Ensemble)",
        timeline: [
          {
            segment_id: "seg_01",
            label: "Music",
            start_sec: 0.0,
            end_sec: 22.0,
            start_time: "00:00",
            end_time: "00:22",
            avg_confidence: 94.5,
            review_status: "Confirmed",
            needs_review: false,
            window_count: 11
          },
          {
            segment_id: "seg_02",
            label: "Advertisement",
            start_sec: 22.0,
            end_sec: 41.0,
            start_time: "00:22",
            end_time: "00:41",
            avg_confidence: 89.2,
            review_status: "Confirmed",
            needs_review: false,
            window_count: 9
          },
          {
            segment_id: "seg_03",
            label: "Jingle",
            start_sec: 41.0,
            end_sec: 48.0,
            start_time: "00:41",
            end_time: "00:48",
            avg_confidence: 58.4,
            review_status: "Needs Review",
            needs_review: true,
            window_count: 4
          },
          {
            segment_id: "seg_04",
            label: "Music",
            start_sec: 48.0,
            end_sec: 120.0,
            start_time: "00:48",
            end_time: "01:20",
            avg_confidence: 96.1,
            review_status: "Confirmed",
            needs_review: false,
            window_count: 36
          },
          {
            segment_id: "seg_05",
            label: "Advertisement",
            start_sec: 120.0,
            end_sec: 180.0,
            start_time: "01:20",
            end_time: "03:00",
            avg_confidence: 91.0,
            review_status: "Confirmed",
            needs_review: false,
            window_count: 28
          }
        ]
      });
      setIsAnalyzing(false);
    }, 800);
  };

  const handleOpenCorrection = (seg) => {
    setEditingSegment(seg);
    setCorrectionLabel(seg.label === 'Music' ? 'music_song' : seg.label === 'Advertisement' ? 'advertisement' : 'promotional_jingle');
    setCorrectionNotes(`Human correction for segment ${seg.start_time}-${seg.end_time}`);
    setCorrectionSuccessMsg(null);
  };

  const handleSaveCorrection = async () => {
    if (!editingSegment || !correctionLabel) return;
    setIsSubmittingCorrection(true);

    try {
      const res = await fetch(`${API_BASE}/correct`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          upload_id: analysisResults?.upload_filename || "radio_capture.wav",
          start_sec: editingSegment.start_sec,
          end_sec: editingSegment.end_sec,
          corrected_label: correctionLabel,
          notes: correctionNotes
        })
      });

      const data = await res.json();
      if (res.ok) {
        setCorrectionSuccessMsg(`Saved human_verified correction! Model dataset updated with '${correctionLabel}'.`);
        
        setAnalysisResults(prev => {
          if (!prev) return prev;
          const updatedTimeline = prev.timeline.map(s => {
            if (s.segment_id === editingSegment.segment_id) {
              const prettyLabel = correctionLabel === 'music_song' ? 'Music' : correctionLabel === 'advertisement' ? 'Advertisement' : 'Jingle';
              return {
                ...s,
                label: prettyLabel,
                review_status: 'Human Verified',
                needs_review: false
              };
            }
            return s;
          });
          return { ...prev, timeline: updatedTimeline };
        });

        setTimeout(() => setEditingSegment(null), 1500);
      } else {
        alert(data.detail || 'Correction failed to save.');
      }
    } catch (err) {
      alert('Error saving correction: ' + err.message);
    } finally {
      setIsSubmittingCorrection(false);
    }
  };

  const getClassBadgeStyle = (label) => {
    switch (label) {
      case 'Music':
      case 'music_song':
        return 'bg-blue-950/80 text-blue-400 border-blue-800';
      case 'Advertisement':
      case 'advertisement':
        return 'bg-rose-950/80 text-rose-400 border-rose-800';
      case 'Jingle':
      case 'promotional_jingle':
        return 'bg-amber-950/80 text-amber-400 border-amber-800';
      default:
        return 'bg-slate-900 text-slate-400 border-slate-700';
    }
  };

  return (
    <div className="space-y-8 pb-12">
      
      {/* Header */}
      <div className="border-b border-slate-800 pb-4">
        <h1 className="text-xl font-bold text-white flex items-center gap-2">
          <Activity className="w-5 h-5 text-cyan-400" /> Automatic Audio Analyzer & Timeline
        </h1>
        <p className="text-xs text-slate-400 mt-1">
          Scikit-Learn Random Forest audio classification, temporal window smoothing, and 3-class timestamped content timeline generation.
        </p>
      </div>

      {/* 1. INPUT & WINDOWING CONFIGURATION */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* Audio Upload Form */}
        <div className="lg:col-span-2 bg-slate-900/80 rounded-xl p-5 border border-slate-800 space-y-4">
          <h2 className="text-xs font-semibold text-slate-300 uppercase tracking-wider font-mono flex items-center gap-2">
            <FileAudio className="w-4 h-4 text-cyan-400" /> Audio Stream Recording Input
          </h2>

          <form onSubmit={handleFileUpload} className="space-y-4">
            <div className="border border-dashed border-slate-700 hover:border-cyan-500/50 rounded-lg p-5 text-center cursor-pointer">
              <input 
                type="file" 
                accept=".wav,.mp3,.m4a,.ogg" 
                onChange={(e) => setFile(e.target.files[0])}
                className="hidden"
                id="continuous-audio-input"
              />
              <label htmlFor="continuous-audio-input" className="cursor-pointer block">
                <Volume2 className="w-8 h-8 text-slate-400 mx-auto mb-2" />
                <span className="text-xs font-medium text-slate-200">
                  {file ? file.name : "Select Continuous Radio Audio Recording (WAV / MP3)"}
                </span>
                <p className="text-[11px] text-slate-500 mt-1">
                  Upload raw continuous audio for automatic 3-class timeline analysis
                </p>
              </label>
            </div>

            <div className="flex flex-col sm:flex-row items-center gap-3">
              <button
                type="submit"
                disabled={!file || isAnalyzing}
                className="flex-1 w-full bg-cyan-600 hover:bg-cyan-500 disabled:bg-slate-800 disabled:text-slate-500 text-white font-medium text-xs py-2.5 rounded transition-colors flex items-center justify-center gap-2"
              >
                {isAnalyzing ? 'Analyzing Audio Windows...' : 'Analyze Audio File'}
              </button>

              <button
                type="button"
                onClick={handleDemoAnalysis}
                disabled={isAnalyzing}
                className="w-full sm:w-auto px-4 py-2.5 bg-slate-800 hover:bg-slate-700 text-amber-300 text-xs font-medium rounded border border-slate-700 flex items-center justify-center gap-2"
              >
                <Play className="w-3.5 h-3.5 text-amber-400" /> Run Demo Data Preview
              </button>
            </div>
          </form>

          {errorMessage && (
            <div className="p-3 bg-rose-950/40 border border-rose-800 text-rose-300 rounded text-xs">
              {errorMessage}
            </div>
          )}
        </div>

        {/* Pipeline Parameters */}
        <div className="bg-slate-900/80 rounded-xl p-5 border border-slate-800 space-y-4">
          <h2 className="text-xs font-semibold text-slate-300 uppercase tracking-wider font-mono flex items-center gap-2">
            <Sliders className="w-4 h-4 text-cyan-400" /> Pipeline Parameters
          </h2>

          <div className="space-y-3 text-xs">
            <div>
              <label className="text-slate-400 block mb-1 font-mono">Sliding Window Duration</label>
              <div className="flex items-center gap-2">
                <input 
                  type="number"
                  step="0.5"
                  value={windowDuration}
                  onChange={(e) => setWindowDuration(parseFloat(e.target.value))}
                  className="w-full bg-slate-950 border border-slate-800 rounded px-3 py-1.5 text-white font-mono"
                />
                <span className="text-slate-500 font-mono">sec</span>
              </div>
            </div>

            <div>
              <label className="text-slate-400 block mb-1 font-mono">Step Stride</label>
              <div className="flex items-center gap-2">
                <input 
                  type="number"
                  step="0.5"
                  value={stepSize}
                  onChange={(e) => setStepSize(parseFloat(e.target.value))}
                  className="w-full bg-slate-950 border border-slate-800 rounded px-3 py-1.5 text-white font-mono"
                />
                <span className="text-slate-500 font-mono">sec</span>
              </div>
            </div>

            <div>
              <label className="text-slate-400 block mb-1 font-mono font-semibold text-cyan-400">Review Confidence Threshold</label>
              <div className="flex items-center gap-2">
                <input 
                  type="number"
                  value={confidenceThreshold}
                  onChange={(e) => setConfidenceThreshold(parseFloat(e.target.value))}
                  className="w-full bg-slate-950 border border-slate-800 rounded px-3 py-1.5 text-white font-mono"
                />
                <span className="text-slate-500 font-mono">%</span>
              </div>
            </div>
          </div>
        </div>

      </div>

      {/* 2. MODEL INFORMATION PANEL (Requirement #9) */}
      <div className="bg-slate-900/80 rounded-xl p-5 border border-slate-800 space-y-3">
        <h2 className="text-xs font-semibold text-slate-300 uppercase tracking-wider font-mono flex items-center gap-2">
          <Cpu className="w-4 h-4 text-cyan-400" /> Technical Model Information Panel
        </h2>

        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 text-xs font-mono">
          <div className="bg-slate-950 p-3 rounded border border-slate-800">
            <span className="text-slate-500 text-[10px] block">Model Architecture</span>
            <span className="text-cyan-400 font-bold text-[11px] truncate block mt-0.5" title={modelInfo?.model_type}>
              {modelInfo ? modelInfo.model_type.split(" ")[0] : "Random Forest"}
            </span>
          </div>

          <div className="bg-slate-950 p-3 rounded border border-slate-800">
            <span className="text-slate-500 text-[10px] block">Feature Vector Size</span>
            <span className="text-white font-bold mt-0.5 block">
              {modelInfo ? `${modelInfo.feature_count} Features` : "22 Features"}
            </span>
          </div>

          <div className="bg-slate-950 p-3 rounded border border-slate-800">
            <span className="text-slate-500 text-[10px] block">Window Stride</span>
            <span className="text-white font-bold mt-0.5 block">
              {windowDuration}s duration / {stepSize}s step
            </span>
          </div>

          <div className="bg-slate-950 p-3 rounded border border-slate-800">
            <span className="text-slate-500 text-[10px] block">Review Threshold</span>
            <span className="text-amber-400 font-bold mt-0.5 block">
              {confidenceThreshold}%
            </span>
          </div>

          <div className="bg-slate-950 p-3 rounded border border-slate-800 col-span-2">
            <span className="text-slate-500 text-[10px] block">Strict 3 Target Classes</span>
            <div className="flex items-center gap-1.5 mt-1 text-[11px]">
              <span className="px-1.5 py-0.5 rounded bg-blue-950 text-blue-400 border border-blue-800 font-semibold">Music</span>
              <span className="px-1.5 py-0.5 rounded bg-rose-950 text-rose-400 border border-rose-800 font-semibold">Advertisement</span>
              <span className="px-1.5 py-0.5 rounded bg-amber-950 text-amber-400 border border-amber-800 font-semibold">Jingle</span>
            </div>
          </div>
        </div>
      </div>

      {/* 3. AUTOMATIC TIMELINE ANALYSIS RESULTS */}
      {analysisResults && (
        <div className="bg-slate-900/80 rounded-xl p-5 border border-slate-800 space-y-5">
          
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-800 pb-3">
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-sm font-bold text-white flex items-center gap-2">
                  <Clock className="w-4 h-4 text-cyan-400" /> Timestamped Content Timeline
                </h2>
                {isDemoMode && (
                  <span className="px-2 py-0.5 bg-amber-950/80 text-amber-300 border border-amber-700/60 rounded text-[10px] font-mono uppercase font-bold">
                    Demo Data Preview
                  </span>
                )}
              </div>
              <p className="text-xs text-slate-400 mt-0.5 font-mono">
                Source: <span className="text-slate-200">{analysisResults.filename}</span> | Duration: <span className="text-cyan-400">{analysisResults.total_duration_seconds}s</span> | Windows Analyzed: {analysisResults.total_windows_analyzed}
              </p>
            </div>

            <div className="flex items-center gap-2 text-[11px] font-mono">
              <span className="text-slate-400 bg-slate-950 px-2.5 py-1 rounded border border-slate-800">
                Temporal Smoothing: Active (Median Filter)
              </span>
            </div>
          </div>

          {/* Visual Timeline Bar */}
          <div className="space-y-1.5">
            <div className="text-[11px] text-slate-400 font-mono">Class Timeline Interval Distribution:</div>
            <div className="w-full h-8 bg-slate-950 rounded-lg overflow-hidden flex border border-slate-800 p-0.5 gap-0.5">
              {analysisResults.timeline.map((seg, idx) => {
                const pct = ( (seg.end_sec - seg.start_sec) / analysisResults.total_duration_seconds ) * 100;
                const bgColor = seg.label === 'Music' ? 'bg-blue-600' : seg.label === 'Advertisement' ? 'bg-rose-600' : 'bg-amber-500';
                return (
                  <div 
                    key={seg.segment_id || idx}
                    style={{ width: `${Math.max(pct, 4)}%` }}
                    className={`${bgColor} h-full rounded transition-all flex items-center justify-center`}
                    title={`${seg.start_time}-${seg.end_time}: ${seg.label} (${seg.avg_confidence}%)`}
                  >
                    <span className="text-[10px] font-bold text-white truncate px-1 opacity-90">
                      {seg.label}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Timestamped Table View */}
          <div className="overflow-x-auto border border-slate-800 rounded-lg">
            <table className="w-full text-left font-mono text-xs text-slate-300">
              <thead className="bg-slate-950 text-slate-400 border-b border-slate-800 text-[11px] uppercase">
                <tr>
                  <th className="p-3">Time Interval</th>
                  <th className="p-3">Top Predicted Class</th>
                  <th className="p-3">Model Confidence</th>
                  <th className="p-3">Review Status</th>
                  <th className="p-3 text-right">Human Review</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 bg-slate-950/40">
                {analysisResults.timeline.map((seg) => (
                  <tr key={seg.segment_id} className={`hover:bg-slate-900/80 transition-colors ${seg.needs_review ? 'bg-amber-950/20' : ''}`}>
                    <td className="p-3 text-white font-bold">
                      {seg.start_time} – {seg.end_time}
                      <span className="text-[10px] text-slate-500 ml-2 font-normal">
                        ({roundSec(seg.end_sec - seg.start_sec)}s)
                      </span>
                    </td>
                    <td className="p-3">
                      <span className={`px-2.5 py-1 rounded text-xs font-semibold border ${getClassBadgeStyle(seg.label)}`}>
                        {seg.label}
                      </span>
                    </td>
                    <td className="p-3">
                      <div className="flex items-center gap-2">
                        <span className="font-bold text-white">{seg.avg_confidence}%</span>
                        <div className="w-16 h-1.5 bg-slate-800 rounded overflow-hidden">
                          <div 
                            className={`h-full ${seg.avg_confidence < confidenceThreshold ? 'bg-amber-400' : 'bg-emerald-400'}`}
                            style={{ width: `${seg.avg_confidence}%` }}
                          />
                        </div>
                      </div>
                    </td>
                    <td className="p-3">
                      {seg.needs_review ? (
                        <span className="px-2 py-0.5 bg-amber-950 text-amber-400 border border-amber-700/50 rounded text-[11px] flex items-center gap-1 w-max font-bold">
                          <AlertTriangle className="w-3 h-3" /> Needs Review
                        </span>
                      ) : seg.review_status === 'Human Verified' ? (
                        <span className="px-2 py-0.5 bg-emerald-950 text-emerald-400 border border-emerald-700/50 rounded text-[11px] flex items-center gap-1 w-max font-bold">
                          <CheckCircle className="w-3 h-3" /> Human Verified
                        </span>
                      ) : (
                        <span className="px-2 py-0.5 bg-slate-900 text-slate-300 rounded text-[11px]">
                          Confirmed
                        </span>
                      )}
                    </td>
                    <td className="p-3 text-right">
                      <button
                        onClick={() => handleOpenCorrection(seg)}
                        className={`px-3 py-1 rounded text-xs font-medium border transition-colors flex items-center gap-1.5 ml-auto ${
                          seg.needs_review
                            ? 'bg-amber-600 hover:bg-amber-500 text-white border-amber-500'
                            : 'bg-slate-800 hover:bg-slate-700 text-slate-300 border-slate-700'
                        }`}
                      >
                        <Edit3 className="w-3 h-3" /> Correct Label
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

        </div>
      )}

      {/* 4. OPTIONAL HUMAN CORRECTION MODAL (Requirement #5) */}
      {editingSegment && (
        <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 max-w-md w-full space-y-4">
            
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <Edit3 className="w-4 h-4 text-cyan-400" /> Review & Correct Prediction
              </h3>
              <button 
                onClick={() => setEditingSegment(null)}
                className="text-slate-400 hover:text-white p-1"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="text-xs space-y-1 font-mono text-slate-300 bg-slate-950 p-3 rounded border border-slate-800">
              <div>Interval: <span className="text-cyan-400 font-bold">{editingSegment.start_time} – {editingSegment.end_time}</span></div>
              <div>Top Predicted Class: <span className="text-amber-400 font-bold">{editingSegment.label}</span> ({editingSegment.avg_confidence}% confidence)</div>
              <div>Review Status: <span className="text-rose-400 font-bold">{editingSegment.review_status}</span></div>
            </div>

            <div className="space-y-3">
              <label className="text-xs font-mono text-slate-400 block font-semibold">Select Correct Class (Strict 3 Classes):</label>
              <div className="grid grid-cols-3 gap-2 text-xs">
                {[
                  { id: 'music_song', name: 'Music / Song' },
                  { id: 'advertisement', name: 'Advertisement' },
                  { id: 'promotional_jingle', name: 'Jingle' },
                ].map((item) => (
                  <button
                    key={item.id}
                    onClick={() => setCorrectionLabel(item.id)}
                    className={`py-2 px-2 rounded font-medium border text-center transition-colors ${
                      correctionLabel === item.id 
                        ? 'bg-cyan-600 text-white border-cyan-400' 
                        : 'bg-slate-950 text-slate-300 border-slate-800 hover:bg-slate-800'
                    }`}
                  >
                    {item.name}
                  </button>
                ))}
              </div>

              <div>
                <label className="text-[11px] font-mono text-slate-400 block mb-1">Human Reviewer Notes</label>
                <input 
                  type="text"
                  value={correctionNotes}
                  onChange={(e) => setCorrectionNotes(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded px-3 py-1.5 text-xs text-white"
                />
              </div>
            </div>

            {correctionSuccessMsg && (
              <div className="p-2.5 bg-emerald-950/60 border border-emerald-700 text-emerald-300 rounded text-xs">
                {correctionSuccessMsg}
              </div>
            )}

            <div className="flex items-center justify-end gap-2 border-t border-slate-800 pt-3">
              <button
                onClick={() => setEditingSegment(null)}
                className="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-xs font-medium text-slate-300 rounded"
              >
                Cancel
              </button>
              <button
                onClick={handleSaveCorrection}
                disabled={isSubmittingCorrection}
                className="px-4 py-1.5 bg-emerald-600 hover:bg-emerald-500 text-xs font-medium text-white rounded transition-colors"
              >
                {isSubmittingCorrection ? 'Saving...' : 'Save & Retrain Model Data'}
              </button>
            </div>

          </div>
        </div>
      )}

    </div>
  );
}

function roundSec(val) {
  return Math.round(val * 10) / 10;
}
