import React, { useState, useEffect } from 'react';
import { ClipboardCopy, AlertTriangle, RefreshCcw, Zap, Target, Database, Globe, Hourglass } from 'lucide-react';

export default function App() {
  const [data, setData] = useState(null);
  const [status, setStatus] = useState("Standby");
  const [isLoading, setIsLoading] = useState(true);
  const [selectedFile, setSelectedFile] = useState("log_data/flight-XX-log.json");
  const [availableFiles] = useState([
    "log_data/flight-XX-log.json",
    "log_data/flight-YY-log.json",
    "log_data/flight-ZZ-log.json"
  ]);

  const normalizeData = (raw) => {
    const root = raw.insights ? raw.insights : raw;
    return {
      summary: root.dashboard_summary || {},
      personas: root.persona_top_clicked_ads || [],
      suppression: root.skip_based_suppression_candidates || [],
      source: root.source || {}
    };
  };

  const loadData = async () => {
    setIsLoading(true);
    setStatus("Initiating Production API Call...");
    
    // Create a controller to handle the 30-second timeout
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 60000); // Increase to 60s

    try {
      const response = await fetch(`https://h12xmammda.execute-api.us-east-1.amazonaws.com/prod/?key=${selectedFile}`, {
        method: 'GET',
        //headers: { 'Content-Type': 'application/json' },
        signal: controller.signal // Link the abort signal to the fetch
      });

      clearTimeout(timeoutId); // Request finished in time, clear the timer

      if (!response.ok) throw new Error("Production API Unreachable");

      const result = await response.json();
      setData(normalizeData(result));
      setStatus("Connected: Live Production Stream");
    } catch (err) {
      // If the error is an 'AbortError', it means it hit the 30s limit
      const isTimeout = err.name === 'AbortError';
      console.warn(isTimeout ? "API Timeout (30s reached)" : "API Error", err.message);
      
      setStatus(isTimeout ? "Timeout: Loading Fallback Data..." : "Error: Loading Fallback Data...");
      
      const localRes = await fetch('/data.json');
      const localData = await localRes.json();
      setData(normalizeData(localData));
      setStatus("Mode: Failover (Local Intelligence)");
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => { loadData(); }, []);

  const copyGamKeys = (persona, creativeId) => {
    const targetingString = `cust_params=audience_segment=${persona}&propensity_intent=${creativeId}&source=LLM_Inferred`;
    navigator.clipboard.writeText(targetingString);
    alert(`Targeting String copied for GAM Console!`);
  };

  // Full Screen Loader for the 20-30s wait time
  if (isLoading) return (
    <div className="h-screen flex flex-col items-center justify-center bg-gradient-to-br from-blue-900 to-black text-white p-6">
      <div className="relative">
        <RefreshCcw className="animate-spin text-blue-400 mb-8" size={80} strokeWidth={1} />
        <Hourglass className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 text-blue-200 animate-pulse" size={24} />
      </div>
      <h2 className="text-2xl font-black uppercase tracking-[0.3em] text-center">Analysing Traveler Logs</h2>
      <p className="text-blue-400 font-bold mt-4 animate-pulse flex items-center gap-2">
        <Database size={16} /> {status}
      </p>
      <p className="text-slate-500 text-xs mt-10 max-w-xs text-center leading-relaxed">
        Our LLM is currently processing high-volume travel history. This usually takes 20-30 seconds.
      </p>
    </div>
  );

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-white to-sky-100 text-slate-800 p-8 font-sans">
      
      {/* Header */}
      <header className="flex flex-col md:flex-row justify-between items-center mb-10 gap-4">
        <div>
          <h1 className="text-4xl font-black tracking-tight text-blue-900">
            Airline <span className="text-blue-600">GAM Analytics Intelligence</span>
          </h1>
          <div className="flex items-center mt-2 space-x-4">
            <p className="text-xs font-bold text-blue-400 flex items-center">
              <Globe size={14} className="mr-1" /> {status}
            </p>
            <span className="text-slate-300">|</span>
            <p className="text-xs font-mono text-slate-500 uppercase tracking-tighter">
              Source: {data.source.file_id || "Live_Stream_01"}
            </p>
          </div>
        </div>
        <div className="flex flex-col md:flex-row items-center gap-3">
          <div className="flex items-center gap-2 bg-white px-5 py-3 rounded-2xl shadow-lg shadow-blue-100 border border-blue-50">
            <label className="text-xs font-black text-blue-900 uppercase tracking-wider">Log File:</label>
            <select 
              value={selectedFile}
              onChange={(e) => setSelectedFile(e.target.value)}
              className="text-xs font-mono bg-gradient-to-br from-blue-50 to-white border-2 border-blue-200 rounded-xl px-4 py-2 text-slate-800 font-semibold hover:border-blue-400 hover:shadow-md focus:outline-none focus:border-blue-600 focus:ring-2 focus:ring-blue-300 transition-all cursor-pointer"
            >
              {availableFiles.map(file => (
                <option key={file} value={file}>
                  {file.replace('log_data/', '')}
                </option>
              ))}
            </select>
          </div>
          <button onClick={loadData} className="bg-blue-600 hover:bg-blue-700 text-white px-8 py-3 rounded-2xl font-bold shadow-lg shadow-blue-200 transition-all active:scale-95 flex items-center gap-2">
            <RefreshCcw size={18} /> Sync Live Production
          </button>
        </div>
      </header>

      {/* KPI Section */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-10">
        {[
          { label: "Inventory Eligible", val: data.summary.users_ads_eligible, bg: "bg-blue-600", text: "text-white" },
          { label: "Actual Engagement", val: data.summary.ad_total_clicks, bg: "bg-white", text: "text-blue-600" },
          { label: "User Friction (Skips)", val: data.summary.ad_total_skips, bg: "bg-pink-500", text: "text-white" },
          { label: "Targetable Users", val: data.summary.users_marketing_opt_in, bg: "bg-purple-600", text: "text-white" }
        ].map((stat, i) => (
          <div key={i} className={`${stat.bg} ${stat.text} p-6 rounded-3xl shadow-xl shadow-blue-100`}>
            <p className="text-[10px] uppercase font-black opacity-80 tracking-widest">{stat.label}</p>
            <h2 className="text-4xl font-black mt-1">{stat.val || "0"}</h2>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Main Panel */}
        <div className="lg:col-span-2 bg-white p-8 rounded-[3rem] shadow-2xl shadow-blue-100 border border-blue-50">
          <div className="flex items-center justify-between mb-8 border-b border-slate-100 pb-4">
            <h3 className="text-xl font-black text-blue-900 flex items-center">
              <Target className="mr-2 text-blue-500" /> Optimized GAM Custom Parameters
            </h3>
            <span className="text-[10px] font-bold text-slate-400 uppercase tracking-widest italic">LLM-Generated</span>
          </div>
          
          <div className="space-y-6">
            {data.personas.map((p, i) => (
              <div key={i} className="flex justify-between items-center p-6 bg-slate-50/50 rounded-3xl border border-slate-100 hover:border-blue-300 transition-all group">
                <div className="flex-1">
                  <span className="text-[9px] font-black uppercase text-blue-500 tracking-[0.2em]">Audience Segment (Inferred)</span>
                  <p className="text-xl font-black text-slate-800 mt-1">{p.persona.replace(/_/g, ' ')}</p>
                  <div className="mt-3 flex items-center space-x-4">
                    <span className="text-[11px] font-bold text-slate-500">
                      High-Propensity Creative: <span className="text-blue-700 font-black">{p.top_clicked_ads?.[0]?.creative_id}</span>
                    </span>
                    <span className="bg-blue-100 text-blue-700 text-[10px] font-black px-3 py-1 rounded-full uppercase">
                      Reach: {p.users} Users
                    </span>
                  </div>
                </div>
                <button 
                  onClick={() => copyGamKeys(p.persona, p.top_clicked_ads?.[0]?.creative_id)}
                  className="bg-white group-hover:bg-blue-600 group-hover:text-white text-blue-600 p-5 rounded-[2rem] shadow-sm border border-slate-200 group-hover:border-blue-600 transition-all flex flex-col items-center justify-center gap-1"
                >
                  <ClipboardCopy size={20} />
                  <span className="text-[8px] font-black uppercase tracking-tighter">Copy Key</span>
                </button>
              </div>
            ))}
          </div>
        </div>

        {/* Action Panel */}
        <div className="space-y-8">
          <div className="bg-gradient-to-br from-blue-700 to-indigo-900 p-8 rounded-[3rem] text-white shadow-2xl relative overflow-hidden">
            <div className="flex items-center gap-2 mb-4 relative z-10">
              <Zap size={20} className="text-yellow-400 fill-current" />
              <h3 className="font-black uppercase text-xs tracking-[0.2em] opacity-80">Injection Strategy</h3>
            </div>
            <p className="text-lg font-bold leading-tight mb-8 relative z-10">
              "Neutralize <span className="text-sky-300 italic">'null'</span> parameters with LLM metadata to trigger high-value premium creatives."
            </p>
            <div className="bg-black/20 p-5 rounded-2xl border border-white/10 relative z-10">
              <p className="text-[9px] uppercase font-black mb-3 text-blue-200 tracking-widest">Production Injection Snippet</p>
              <code className="text-[11px] font-mono break-all text-sky-200 bg-black/30 p-2 block rounded-lg">
                cust_params=travel_history=recurrent&intent_class=high_net&pref_creative=HSBC_Wealth
              </code>
            </div>
          </div>

          <div className="bg-white p-8 rounded-[3rem] shadow-2xl shadow-pink-100 border border-pink-50">
            <h3 className="text-pink-600 font-black mb-6 flex items-center uppercase tracking-widest text-[10px]">
              <AlertTriangle size={16} className="mr-2" /> High-Friction Content (Suppression)
            </h3>
            <div className="space-y-3">
              {data.suppression.map((c, i) => (
                <div key={i} className="flex justify-between items-center p-4 bg-pink-50/50 rounded-2xl border border-pink-100 transition-all hover:bg-pink-50">
                  <span className="text-[11px] font-bold text-slate-600 uppercase tracking-tight">{c.creative_id}</span>
                  <button className="bg-pink-600 text-white text-[9px] font-black px-4 py-1.5 rounded-full uppercase hover:bg-pink-700">
                    Suppress
                  </button>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}