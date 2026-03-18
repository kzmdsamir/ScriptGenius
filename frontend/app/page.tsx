"use client";

import { useEffect, useState, useCallback } from "react";
import { 
  Search, FileText, TrendingUp, Eye, Sparkles, 
  ChevronRight, ListFilter, Zap, ArrowRight,
  Loader2, CheckCircle2, AlertCircle, Bookmark, Share2,
  X, Languages, Save, Youtube, Star, Copy, Pencil, Info
} from "lucide-react";
import Link from "next/link";
import { Sidebar } from "@/components/Sidebar";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { 
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
  DialogFooter
} from "@/components/ui/dialog";
import { Textarea } from "@/components/ui/textarea";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";
import { supabase } from "@/lib/supabase";
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

interface Script {
  id: string;
  title: string;
  content: string;
  hook: string;
  category: string;
  performance_score: number;
  views: number;
  engagement_rate: number;
  is_top_script: boolean;
  source?: string;
  created_at: string;
}

interface IngestionJob {
  id: string;
  url: string;
  status: 'queued' | 'processing' | 'done' | 'failed';
  progress: number;
  updated_at: string;
}

export default function Dashboard() {
  const [scripts, setScripts] = useState<Script[]>([]);
  const [activeJobs, setActiveJobs] = useState<IngestionJob[]>([]);
  const [selectedScript, setSelectedScript] = useState<Script | null>(null);
  const [loading, setLoading] = useState(true);
  
  // Intelligence State
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [suggestions, setSuggestions] = useState<string>("");
  const [similarScripts, setSimilarScripts] = useState<any[]>([]);
  const [searchQuery, setSearchQuery] = useState("");
  const [activeTab, setActiveTab] = useState<"analysis" | "rewrite">("analysis");
  const [viralAnalysis, setViralAnalysis] = useState<any>(null);
  const [activeTransTab, setActiveTransTab] = useState<string>("youtube_pro");

  // Rewrite State
  const [rewriteMode, setRewriteMode] = useState<"concise" | "full">("concise");
  const [isRewriting, setIsRewriting] = useState(false);
  const [rewrittenContent, setRewrittenContent] = useState<string>("");
  const [rewriteStatus, setRewriteStatus] = useState<string>("");

  // Layout State (Phase 4.6)
  const [zoneCWidth, setZoneCWidth] = useState(380);
  const [isFocusMode, setIsFocusMode] = useState(false);
  const [isResizing, setIsResizing] = useState(false);

  // Ingestion State
  const [isAddModalOpen, setIsAddModalOpen] = useState(false);
  const [youtubeUrls, setYoutubeUrls] = useState("");
  const [isIngesting, setIsIngesting] = useState(false);

  // Persistent Layout Memory
  useEffect(() => {
    const savedWidth = localStorage.getItem('zoneCWidth');
    if (savedWidth) setZoneCWidth(parseInt(savedWidth));
  }, []);

  useEffect(() => {
    if (zoneCWidth !== 380) {
      localStorage.setItem('zoneCWidth', zoneCWidth.toString());
    }
  }, [zoneCWidth]);

  // Resizing Logic
  const startResizing = useCallback((e: React.MouseEvent) => {
    setIsResizing(true);
    e.preventDefault();
  }, []);

  const stopResizing = useCallback(() => {
    setIsResizing(false);
  }, []);

  const resize = useCallback((e: MouseEvent) => {
    if (isResizing) {
      const newWidth = window.innerWidth - e.clientX;
      if (newWidth > 320 && newWidth < 800) {
        setZoneCWidth(newWidth);
      }
    }
  }, [isResizing]);

  useEffect(() => {
    if (isResizing) {
      window.addEventListener('mousemove', resize);
      window.addEventListener('mouseup', stopResizing);
    } else {
      window.removeEventListener('mousemove', resize);
      window.removeEventListener('mouseup', stopResizing);
    }
    return () => {
      window.removeEventListener('mousemove', resize);
      window.removeEventListener('mouseup', stopResizing);
    };
  }, [isResizing, resize, stopResizing]);

  // Fetch initial data
  useEffect(() => {
    fetchScripts();
    fetchActiveJobs();
    
    // Subscribe to ingestion jobs
    const channel = (supabase as any)
      .channel('ingestion_jobs')
      .on('postgres_changes', { event: '*', table: 'ingestion_jobs' }, () => {
        fetchActiveJobs();
        fetchScripts(); // Refresh scripts in case one finished
      })
      .subscribe();

    return () => {
      supabase.removeChannel(channel);
    };
  }, []);

  // Manual Selection - Clear suggestions and viral analysis if not loaded
  useEffect(() => {
    if (selectedScript) {
      setSuggestions("");
      setSimilarScripts([]);
      setViralAnalysis(null);
    }
  }, [selectedScript?.id]);

  const fetchIntelligence = async (scriptId: string) => {
    setIsAnalyzing(true);
    setSuggestions("");
    setViralAnalysis(null);
    try {
      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/v1/analyze`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-API-Key': process.env.NEXT_PUBLIC_API_KEY || ''
        },
        body: JSON.stringify({
          script_id: scriptId,
          include_suggestions: true,
          top_k: 3
        })
      });
      
      if (!response.ok) throw new Error('Analysis failed');
      const data = await response.json();
      setSuggestions(data.suggestions || "No specific suggestions for this script yet.");
      setSimilarScripts(data.similar_scripts || []);
      if (data.viral_analysis) {
        setViralAnalysis(data.viral_analysis);
      }
    } catch (error) {
      console.error("Intelligence fetch error:", error);
      setSuggestions("Failed to load AI suggestions. Verify backend connection.");
    } finally {
      setIsAnalyzing(false);
    }
  };

  const handlePlatformRewrite = async (platform: string) => {
    if (!selectedScript || !viralAnalysis) return;
    
    setIsRewriting(true);
    setRewrittenContent("");
    setRewriteStatus(`Optimizing for ${platform.toUpperCase()}...`);
    setActiveTab("rewrite");

    try {
      const resp = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/v1/analyze/rewrite/platform`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-API-Key': process.env.NEXT_PUBLIC_API_KEY || ''
        },
        body: JSON.stringify({
          script_id: selectedScript.id,
          platform: platform,
          strategic_context: viralAnalysis.audit_report
        })
      });

      if (!resp.ok) throw new Error("Platform rewrite failed");
      const data = await resp.json();
      setRewrittenContent(data.content);
      setRewriteStatus("REWRITE COMPLETE");
    } catch (error) {
      console.error("Platform rewrite error:", error);
      setRewriteStatus("Rewrite Error");
    } finally {
      setIsRewriting(false);
    }
  };

  const fetchScripts = async () => {
    try {
      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/v1/scripts`, {
        headers: {
          'X-API-Key': process.env.NEXT_PUBLIC_API_KEY || ''
        }
      });
      if (!response.ok) throw new Error("Fetch failed");
      const data = await response.json();
      setScripts(data || []);
      
      // Auto-select first script if none selected
      if (data && data.length > 0 && !selectedScript) {
        setSelectedScript(data[0]);
      }
    } catch (error) {
      console.error("Error fetching scripts:", error);
    } finally {
      setLoading(false);
    }
  };

  const fetchActiveJobs = async () => {
    const { data } = await supabase
      .from("ingestion_jobs")
      .select("*")
      .in('status', ['queued', 'processing'])
      .order('updated_at', { ascending: false });
    
    setActiveJobs(data || []);
  };

  const handleRewrite = async () => {
    if (!selectedScript) return;
    
    setIsRewriting(true);
    setRewrittenContent("");
    setRewriteStatus("Initializing AI Engine...");
    setActiveTab("rewrite");

    try {
      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/v1/analyze/rewrite`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-API-Key': process.env.NEXT_PUBLIC_API_KEY || ''
        },
        body: JSON.stringify({
          script_id: selectedScript.id,
          rewrite_mode: rewriteMode,
          stream: true
        })
      });

      if (!response.ok) throw new Error("Rewrite failed");

      const reader = response.body?.getReader();
      const decoder = new TextDecoder();
      let done = false;

      while (!done && reader) {
        const { value, done: streamDone } = await reader.read();
        done = streamDone;
        const chunk = decoder.decode(value);
        const lines = chunk.split('\n');

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const data = JSON.parse(line.substring(6));
              if (data.stage === 'generating' || data.stage === 'done') {
                if (data.chunk) {
                  setRewrittenContent(prev => prev + data.chunk);
                }
              }
              if (data.stage) {
                setRewriteStatus(data.stage.replace('_', ' ').toUpperCase());
              }
            } catch (e) {
              console.warn("SSE parse error", e);
            }
          }
        }
      }
      setRewriteStatus("OPTIMIZATION COMPLETE");
    } catch (error) {
      console.error("Rewrite error:", error);
      setRewriteStatus("AI Error: Check backend");
    } finally {
      setIsRewriting(false);
    }
  };

  const handleExport = async (format: 'txt' | 'md' = 'md') => {
    if (!selectedScript) return;
    try {
      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/v1/scripts/${selectedScript.id}/export?format=${format}`, {
        headers: {
          'X-API-Key': process.env.NEXT_PUBLIC_API_KEY || ''
        }
      });
      if (!response.ok) throw new Error("Export failed");
      
      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${selectedScript.title.toLowerCase().replace(/\s+/g, '-')}.${format}`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
    } catch (error) {
      console.error("Export error:", error);
    }
  };

  const handleIngest = async () => {
    if (!youtubeUrls.trim()) return;
    
    setIsIngesting(true);
    const urls = youtubeUrls.split('\n').map(u => u.trim()).filter(u => u !== "");

    try {
      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/v1/youtube/ingest`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-API-Key': process.env.NEXT_PUBLIC_API_KEY || ''
        },
        body: JSON.stringify({ urls })
      });

      if (!response.ok) throw new Error("Ingestion request failed");
      
      setYoutubeUrls("");
      setIsAddModalOpen(false);
      fetchActiveJobs(); // Immediately look for the new jobs
    } catch (error) {
      console.error("Ingestion error:", error);
    } finally {
      setIsIngesting(false);
    }
  };

  const handleStarToggle = async (e: React.MouseEvent, scriptId: string, currentStatus: boolean) => {
    e.stopPropagation();
    try {
      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/v1/scripts/${scriptId}/promote`, {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
          'X-API-Key': process.env.NEXT_PUBLIC_API_KEY || ''
        },
        body: JSON.stringify({ is_top_script: !currentStatus })
      });
      
      if (!response.ok) throw new Error("Star toggle failed");
      
      setScripts(prev => prev.map(s => s.id === scriptId ? { ...s, is_top_script: !currentStatus } : s));
      if (selectedScript?.id === scriptId) {
        setSelectedScript(prev => prev ? { ...prev, is_top_script: !currentStatus } : null);
      }
    } catch (error) {
      console.error("Star toggle error:", error);
    }
  };

  const handleSaveOptimizedVersion = async () => {
    if (!rewrittenContent || !selectedScript) return;
    setIsRewriting(true);
    setRewriteStatus("Saving to Library...");
    
    try {
      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/v1/scripts`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-API-Key': process.env.NEXT_PUBLIC_API_KEY || ''
        },
        body: JSON.stringify({
          title: `${selectedScript.title} [AI Optimized]`,
          content: rewrittenContent,
          category: selectedScript.category,
          source: 'ai_rewrite'
        })
      });

      if (!response.ok) throw new Error("Save failed");
      fetchScripts();
      setRewriteStatus("SAVED SUCCESSFULLY");
    } catch (error) {
      console.error("Save error:", error);
      setRewriteStatus("SAVE FAILED");
    } finally {
      setIsRewriting(false);
    }
  };

  const filteredScripts = scripts
    .filter((script) =>
      script.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
      script.category?.toLowerCase().includes(searchQuery.toLowerCase())
    )
    .sort((a, b) => {
      // Sort by Starred first
      if (a.is_top_script && !b.is_top_script) return -1;
      if (!a.is_top_script && b.is_top_script) return 1;
      // Then by Date
      return new Date(b.created_at).getTime() - new Date(a.created_at).getTime();
    });

  const manualScripts = filteredScripts.filter(s => s.source !== 'ai_rewrite');
  const aiScripts = filteredScripts.filter(s => s.source === 'ai_rewrite');

  const formatNumber = (num: number) => {
    if (num >= 1000000) return (num / 1000000).toFixed(1) + "M";
    if (num >= 1000) return (num / 1000).toFixed(1) + "K";
    return num.toString();
  };

  return (
    <div className="flex h-screen bg-background overflow-hidden text-foreground">
      {/* Sidebar - Optional, or we can integrate it into Zone A */}
      <Sidebar />

      {/* Main Dashboard Layout (Tri-Pane) */}
      <main className="flex-1 flex overflow-hidden">
        
        {/* ZONE A: Script Explorer (25% / 320px) */}
        <section className={cn(
          "w-80 flex flex-col border-r border-white/5 bg-card/20 backdrop-blur-sm transition-all duration-300",
          isFocusMode ? "-ml-80 opacity-0 pointer-events-none" : "ml-0 opacity-100"
        )}>
          <div className="p-4 border-b border-white/5 space-y-4">
              <h2 className="text-lg font-bold flex items-center gap-2">
                <Bookmark className="h-5 w-5 text-accent" />
                Library
              </h2>
            <div className="relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-muted-foreground" />
              <Input 
                placeholder="Search scripts..." 
                className="pl-9 h-9 bg-white/5 border-white/5 focus-visible:ring-accent/50 text-sm"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
              />
            </div>

            <div className="grid grid-cols-2 gap-2 pt-2">
              <Link href="/scripts/new/draft" className="group">
                <div className="p-3 rounded-2xl bg-accent/5 border border-accent/10 hover:bg-accent/10 hover:border-accent/30 transition-all text-center space-y-2">
                  <div className="mx-auto w-8 h-8 rounded-xl bg-accent/10 flex items-center justify-center group-hover:scale-110 transition-transform">
                    <FileText className="h-4 w-4 text-accent" />
                  </div>
                  <div className="text-[10px] font-bold text-accent/80">Draft Script</div>
                </div>
              </Link>
              <Link href="/scripts/new/import" className="group">
                <div className="p-3 rounded-2xl bg-white/5 border border-white/5 hover:bg-white/10 hover:border-white/20 transition-all text-center space-y-2">
                  <div className="mx-auto w-8 h-8 rounded-xl bg-white/10 flex items-center justify-center group-hover:scale-110 transition-transform">
                    <Youtube className="h-4 w-4 text-white/50" />
                  </div>
                  <div className="text-[10px] font-bold text-muted-foreground">Import URL</div>
                </div>
              </Link>
            </div>
          </div>

          <div className="flex-1 overflow-y-auto p-2 space-y-4 no-scrollbar">
            {/* Active Ingestion Jobs */}
            {activeJobs.length > 0 && (
              <div className="space-y-2 mb-6">
                <h3 className="text-[10px] uppercase tracking-widest text-accent font-black px-2 flex items-center gap-2">
                  <Loader2 className="h-2.5 w-2.5 animate-spin" /> Ingestion Active
                </h3>
                {activeJobs.map(job => (
                  <div key={job.id} className="p-3 rounded-xl bg-accent/5 border border-accent/20 space-y-2">
                    <div className="flex justify-between items-center text-[10px] font-bold">
                      <span className="truncate w-32 text-accent/80">{job.url}</span>
                      <span className="text-foreground">{job.progress}%</span>
                    </div>
                    <div className="h-1 w-full bg-white/5 rounded-full overflow-hidden">
                      <div 
                        className="h-full bg-accent transition-all duration-500 rounded-full" 
                        style={{ width: `${job.progress}%` }} 
                      />
                    </div>
                  </div>
                ))}
              </div>
            )}

            {/* Script List */}
            <div className="space-y-6">
              {loading ? (
                <div className="flex flex-col items-center justify-center h-40 text-muted-foreground text-sm gap-2">
                  <Loader2 className="h-6 w-6 animate-spin text-accent" />
                  <span className="font-mono text-[10px] uppercase tracking-tighter opacity-50">Syncing database...</span>
                </div>
              ) : (
                <>
                  {/* User Scripts Section */}
                  <ScriptSection 
                    title="User Scripts" 
                    scripts={manualScripts} 
                    selectedId={selectedScript?.id}
                    onSelect={setSelectedScript}
                    onStar={handleStarToggle}
                  />

                  {/* AI Optimized Section */}
                  {aiScripts.length > 0 && (
                    <ScriptSection 
                      title="AI Optimized Versions" 
                      scripts={aiScripts} 
                      selectedId={selectedScript?.id}
                      onSelect={setSelectedScript}
                      onStar={handleStarToggle}
                      isAI
                    />
                  )}
                </>
              )}
            </div>
          </div>
        </section>

        {/* ZONE B: Content Workspace (50% / flex-1) */}
        <section className={cn(
          "flex-1 flex flex-col min-w-0 bg-background relative overflow-hidden transition-all duration-300",
          isFocusMode ? "opacity-0 pointer-events-none" : "opacity-100"
        )}>
          {/* Header */}
          <header className="h-16 border-b border-white/5 flex items-center justify-between px-6 bg-card/10 backdrop-blur-sm">
            <div className="flex items-center gap-4">
              <div className="p-2 rounded-lg bg-accent/10 border border-accent/20">
                <FileText className="h-5 w-5 text-accent" />
              </div>
              <div className="min-w-0">
                <h1 className="text-lg font-bold truncate leading-tight">
                  {selectedScript?.title || "Select a script"}
                </h1>
                <div className="flex items-center gap-2 text-[11px] text-muted-foreground uppercase tracking-wider font-semibold">
                  <span>{selectedScript?.category}</span>
                  <span>•</span>
                  <span>{selectedScript?.created_at ? new Date(selectedScript.created_at).toLocaleDateString() : "--"}</span>
                </div>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <Button 
                variant="outline" 
                size="sm" 
                className="h-8 border-white/10 hover:bg-white/5 text-xs"
                onClick={() => handleExport('md')}
              >
                <Share2 className="h-3.5 w-3.5 mr-2" /> Export
              </Button>
              <Button size="sm" className="h-8 bg-accent text-accent-foreground hover:bg-accent/90 text-xs font-bold">
                Save Changes
              </Button>
            </div>
          </header>

          {/* Editor/Viewer */}
          <div className="flex-1 overflow-y-auto p-8 lg:p-12 no-scrollbar">
            <div className="max-w-3xl mx-auto space-y-8">
              {/* YAML Frontmatter Placeholder */}
              <div className="glass-panel p-4 rounded-xl text-[11px] font-mono text-muted-foreground/80 space-y-1 border-dashed">
                <div className="flex justify-between items-center mb-2 border-b border-white/5 pb-2">
                  <span className="text-accent/70 font-bold uppercase tracking-widest text-[9px]">Metadata</span>
                  <Badge variant="outline" className="text-[9px] border-accent/20 text-accent">TOP SCRIPT</Badge>
                </div>
                <div className="grid grid-cols-2 gap-x-4">
                  <div>performance_score: <span className="text-foreground">{selectedScript?.performance_score}</span></div>
                  <div>views: <span className="text-foreground">{selectedScript?.views}</span></div>
                  <div>engagement: <span className="text-foreground">{(selectedScript?.engagement_rate ?? 0).toFixed(1)}%</span></div>
                  <div>category: <span className="text-foreground">{selectedScript?.category}</span></div>
                </div>
              </div>

              {/* Main Content Area */}
              <div className="prose prose-invert prose-lg max-w-none">
                <div className="text-3xl font-black mb-8 flex items-center gap-4 tracking-tight">
                  <span className="bg-clip-text text-transparent bg-gradient-to-r from-foreground to-foreground/50">
                    {selectedScript?.title}
                  </span>
                  {selectedScript?.is_top_script && <Sparkles className="h-6 w-6 text-accent animate-pulse" />}
                </div>
                
                <div className={cn(
                  "min-h-[500px] text-lg leading-[1.8] text-foreground/90 font-sans selection:bg-accent/40 prose prose-invert max-w-none prose-p:mb-6 prose-headings:text-accent prose-strong:text-accent/90 transition-all duration-500",
                  "p-8 rounded-[2rem] bg-white/[0.02] border border-white/5 shadow-2xl backdrop-blur-3xl"
                )}>
                  {selectedScript?.content ? (
                    <ReactMarkdown remarkPlugins={[remarkGfm]}>
                      {selectedScript.content}
                    </ReactMarkdown>
                  ) : (
                    <div className="flex flex-col items-center justify-center h-full text-muted-foreground/30 py-40 italic">
                      <Zap className="h-20 w-20 mb-6 animate-pulse opacity-20" />
                      <p className="text-xl font-bold tracking-widest uppercase">Select a script to begin optimizing</p>
                    </div>
                  )}
                </div>
              </div>
            </div>
          </div>
          
          {/* Status Bar */}
          <div className="h-10 border-t border-white/5 bg-card/20 flex items-center justify-between px-6 text-[10px] text-muted-foreground font-mono">
            <div className="flex items-center gap-4">
              <span>WORDS: {selectedScript?.content?.split(/\s+/).length || 0}</span>
              <span>CHARACTERS: {selectedScript?.content?.length || 0}</span>
            </div>
            <div className="flex items-center gap-2">
              <span className="flex items-center gap-1">
                <div className="h-1.5 w-1.5 rounded-full bg-emerald-500 shadow-[0_0_8px_rgba(16,185,129,0.5)]" />
                Live Sync Active
              </span>
            </div>
          </div>
        </section>

        {/* RESIZE HANDLE (Phase 4.6) */}
        {!isFocusMode && (
          <div 
            onMouseDown={startResizing}
            className={cn(
              "w-1.5 hover:w-2 bg-transparent hover:bg-accent/30 cursor-col-resize transition-all duration-200 z-50 flex items-center justify-center group",
              isResizing ? "bg-accent/50 w-2" : ""
            )}
          >
            <div className="h-8 w-[1px] bg-white/10 group-hover:bg-accent/50" />
          </div>
        )}

        {/* ZONE C: Intelligence Panel (Resizable) */}
        <section 
          style={{ width: isFocusMode ? '100%' : `${zoneCWidth}px` }}
          className={cn(
            "flex flex-col border-l border-white/5 bg-card/30 backdrop-blur-xl relative transition-all duration-500",
            isFocusMode ? "fixed inset-0 z-[100] bg-background/95" : ""
          )}
        >
          {/* Tabs & Fullscreen Toggle */}
          <div className="flex items-center gap-2 p-4 pb-0">
            <div className="flex-1 flex p-1 rounded-xl bg-white/5 border border-white/5">
              <button 
                onClick={() => setActiveTab("analysis")}
                className={cn(
                  "flex-1 py-1.5 text-[11px] font-bold rounded-lg transition-all",
                  activeTab === "analysis" ? "bg-accent/20 text-accent ring-1 ring-accent/30 shadow-lg" : "text-muted-foreground hover:text-foreground"
                )}
              >
                Intelligence
              </button>
              <button 
                onClick={() => setActiveTab("rewrite")}
                className={cn(
                  "flex-1 py-1.5 text-[11px] font-bold rounded-lg transition-all",
                  activeTab === "rewrite" ? "bg-accent/20 text-accent ring-1 ring-accent/30 shadow-lg" : "text-muted-foreground hover:text-foreground"
                )}
              >
                Rewrite
              </button>
            </div>
            <Button 
              size="icon" 
              variant="ghost" 
              className={cn(
                "h-9 w-9 rounded-xl border border-white/5 hover:bg-accent/10 hover:text-accent transition-all",
                isFocusMode ? "bg-accent/20 text-accent border-accent/30" : "bg-white/5"
              )}
              onClick={() => setIsFocusMode(!isFocusMode)}
            >
              {isFocusMode ? <ListFilter className="h-4 w-4 rotate-90" /> : <Sparkles className="h-4 w-4" />}
            </Button>
            {isFocusMode && (
              <Button 
                variant="ghost" 
                size="icon" 
                className="h-9 w-9 rounded-xl bg-white/5 hover:bg-red-500/20 hover:text-red-400"
                onClick={() => setIsFocusMode(false)}
              >
                <X className="h-4 w-4" />
              </Button>
            )}
          </div>

          <div className={cn(
            "flex-1 overflow-y-auto px-6 py-2 no-scrollbar",
            isFocusMode ? "max-w-7xl mx-auto w-full py-12" : "space-y-6"
          )}>
            <div className={cn(
              "h-full",
              isFocusMode ? "grid grid-cols-1 lg:grid-cols-2 gap-12" : "space-y-6"
            )}>
              {activeTab === "analysis" ? (
                /* Intelligence View */
                <div className="space-y-8">
                  {/* Phase 8: Strategic Suggestions (Insight Cards) */}
                  {viralAnalysis?.audit_report && (
                    <div className="space-y-4">
                      <div className="flex items-center justify-between">
                        <h2 className="text-[10px] font-black uppercase tracking-[0.2em] text-accent/60">Psychological Audit</h2>
                        <Badge variant="outline" className="text-[10px] border-accent/30 text-accent font-bold">
                          HOOK SCORE: {viralAnalysis?.audit_report?.hook_score || "N/A"}/10
                        </Badge>
                      </div>

                      <div className="grid gap-4">
                        {/* Retention Leak Card */}
                        <div className="p-4 rounded-2xl bg-red-500/5 border border-red-500/10 space-y-2">
                          <div className="flex items-center gap-2 text-red-400 font-bold text-xs uppercase tracking-tight">
                            <AlertCircle className="h-3.5 w-3.5" /> Retention Leak
                          </div>
                          <p className="text-[11px] text-red-100/70 leading-relaxed italic">
                            "{viralAnalysis?.audit_report?.retention_leak || "Searching for leaks..."}"
                          </p>
                        </div>

                        {/* Strategic Swap Card */}
                        <div className="p-5 rounded-3xl bg-emerald-500/5 border border-emerald-500/10 space-y-4 shadow-xl shadow-emerald-500/5">
                          <div className="flex items-center gap-2 text-emerald-400 font-bold text-xs uppercase tracking-tight">
                            <Zap className="h-3.5 w-3.5" /> Strategic Swap
                          </div>
                          <div className="space-y-3">
                            <div className="text-[11px] opacity-40 line-through">
                              {viralAnalysis?.audit_report?.strategic_swap?.before || "..."}
                            </div>
                            <div className="text-[13px] font-medium text-emerald-50/90 leading-snug">
                              {viralAnalysis?.audit_report?.strategic_swap?.after || "Engineering solution..."}
                            </div>
                            <div className="pt-2 border-t border-emerald-500/10 text-[10px] text-emerald-400/60 font-mono italic">
                              REASON: {viralAnalysis?.audit_report?.strategic_swap?.logic || "Optimizing psychological trigger"}
                            </div>
                          </div>
                        </div>
                      </div>
                    </div>
                  )}

                  {/* Phase 8: Omni-Channel Transcreation (Tabs) */}
                  {viralAnalysis?.transcreation && (
                    <div className="space-y-4 pt-4 border-t border-white/5">
                       <h2 className="text-[10px] font-black uppercase tracking-[0.2em] text-accent/60">Omni-Channel Distribution</h2>
                       <div className="flex p-1 rounded-2xl bg-white/5 border border-white/5 overflow-x-auto no-scrollbar">
                          {[
                            { id: "youtube_pro", label: "YouTube Pro", icon: Youtube },
                            { id: "x_thread", label: "X Thread", icon: Share2 },
                            { id: "instagram", label: "Instagram", icon: Sparkles },
                            { id: "facebook", label: "Facebook", icon: Bookmark },
                          ].map((tab) => (
                            <button
                              key={tab.id}
                              onClick={() => setActiveTransTab(tab.id)}
                              className={cn(
                                "flex-shrink-0 flex items-center gap-2 px-4 py-2 text-[10px] font-bold rounded-xl transition-all",
                                activeTransTab === tab.id ? "bg-accent text-accent-foreground shadow-lg" : "text-muted-foreground hover:text-foreground hover:bg-white/5"
                              )}
                            >
                              <tab.icon className="h-3 w-3" />
                              {tab.label}
                            </button>
                          ))}
                       </div>

                       <div className="glass-card p-6 rounded-3xl min-h-[200px] relative group border-white/10">
                          <div className="prose prose-invert prose-sm max-w-none text-[12px] leading-relaxed mb-6">
                            <ReactMarkdown remarkPlugins={[remarkGfm]}>
                              {(() => {
                                const content = viralAnalysis?.transcreation?.[activeTransTab];
                                if (Array.isArray(content)) return content.join('\n\n');
                                if (typeof content === 'string') return content;
                                return "Generating content...";
                              })()}
                            </ReactMarkdown>
                          </div>
                          <div className="flex gap-2">
                             <Button 
                              variant="ghost" 
                              size="sm" 
                              className="w-full bg-white/5 hover:bg-white/10 rounded-xl gap-2 text-[10px] font-bold"
                              onClick={() => {
                                const platform = activeTransTab?.split('_')[0];
                                if (platform) handlePlatformRewrite(platform);
                              }}
                              disabled={!viralAnalysis?.transcreation?.[activeTransTab]}
                            >
                              <Zap className="h-3.5 w-3.5 text-accent" />
                              Rewrite for {(activeTransTab || "").replace('_', ' ').toUpperCase()}
                            </Button>
                            <Button 
                              variant="ghost" 
                              size="sm" 
                              className="w-12 bg-white/5 hover:bg-white/10 rounded-xl"
                              onClick={() => {
                                const content = viralAnalysis?.transcreation?.[activeTransTab];
                                if (content) navigator.clipboard.writeText(content);
                              }}
                              disabled={!viralAnalysis?.transcreation?.[activeTransTab]}
                            >
                              <Copy className="h-3.5 w-3.5" />
                            </Button>
                          </div>
                       </div>
                    </div>
                  )}

                  {/* Suggestions Section (LEGACY) */}
                  {!viralAnalysis && (
                    <div className="space-y-4">
                      <div className="flex items-center justify-between">
                        <h2 className="text-xs font-bold uppercase tracking-widest text-muted-foreground">AI Intelligence</h2>
                        {isAnalyzing && <Loader2 className="h-3 w-3 animate-spin text-accent" />}
                      </div>
                      
                      {/* Intelligence Card */}
                      <div className="glass-card p-6 rounded-3xl relative overflow-hidden group border-white/10">
                        <div className="flex items-center justify-between mb-4">
                          <div className="flex items-center gap-2">
                            <div className="p-2 rounded-xl bg-accent/10 border border-accent/20">
                              <Sparkles className="h-4 w-4 text-accent" />
                            </div>
                            <span className="text-sm font-bold text-accent italic">Strategic Suggestions</span>
                          </div>
                          {isFocusMode && <Badge variant="outline" className="text-[10px] border-accent/30 text-accent">Deep Analysis Mode</Badge>}
                        </div>
                        
                        {isAnalyzing ? (
                          <div className="space-y-3 animate-pulse">
                            <div className="h-4 bg-white/5 rounded w-full" />
                            <div className="h-4 bg-white/5 rounded w-5/6" />
                            <div className="h-4 bg-white/5 rounded w-4/6" />
                          </div>
                        ) : (
                          <div className={cn(
                            "leading-relaxed text-foreground/80 mb-6 prose prose-invert prose-sm max-w-none",
                            isFocusMode ? "text-base" : "text-[12px]"
                          )}>
                            {suggestions ? (
                              <ReactMarkdown remarkPlugins={[remarkGfm]}>
                                {suggestions}
                              </ReactMarkdown>
                            ) : (
                              "Select a script to view AI insights."
                            )}
                          </div>
                        )}
                      </div>
                    </div>
                  )}

                  {/* Run Audit Button */}
                  {(!viralAnalysis || isAnalyzing) && (
                    <Button 
                      variant="ghost" 
                      size={isFocusMode ? "default" : "sm"} 
                      className="w-full justify-between bg-white/5 hover:bg-white/10 rounded-2xl group/btn"
                      disabled={!selectedScript || isAnalyzing}
                      onClick={() => fetchIntelligence(selectedScript!.id)}
                    >
                      Run Synthetic Audit
                      <ChevronRight className="h-4 w-4 group-hover/btn:translate-x-1 transition-transform" />
                    </Button>
                  )}

                  {/* Similarity Section (Keep here!) */}
                  <div className="space-y-3 pt-6 border-t border-white/5">
                    <h3 className="text-[10px] font-bold uppercase tracking-widest text-muted-foreground">Reference Database (RAG)</h3>
                    <div className={cn(
                      "grid gap-3",
                      isFocusMode ? "grid-cols-2" : "grid-cols-1"
                    )}>
                      {similarScripts.length > 0 ? similarScripts.map((s) => (
                        <div 
                          key={s.id} 
                          className="flex items-center gap-4 p-3 rounded-2xl border border-white/5 bg-white/5 hover:bg-white/10 transition-all cursor-pointer group hover:scale-[1.02]"
                          onClick={() => {
                            const script = scripts.find(sc => sc.id === s.id);
                            if (script) setSelectedScript(script);
                          }}
                        >
                          <div className="h-12 w-12 rounded-xl bg-accent/10 border border-accent/20 flex items-center justify-center shrink-0">
                            <TrendingUp className="h-5 w-5 text-accent" />
                          </div>
                          <div className="min-w-0 flex-1">
                            <div className="text-[12px] font-bold truncate group-hover:text-accent transition-colors">{s.title}</div>
                            <div className="flex items-center gap-2 text-[10px] text-muted-foreground">
                              <Badge variant="outline" className="text-[8px] h-4">{(s.similarity * 100).toFixed(1)}%</Badge>
                              <span>{s.category}</span>
                            </div>
                          </div>
                        </div>
                      )) : (
                        <div className="text-center py-8 text-[10px] text-muted-foreground italic border border-dashed border-white/5 rounded-2xl bg-white/2">
                          Run audit to find similar high-performance scripts
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              ) : (
                /* Rewrite View in Focus Mode */
                <div className={cn(
                  "h-full flex flex-col gap-6",
                  isFocusMode ? "lg:col-span-2" : ""
                )}>
                  <div className={cn(
                    "flex gap-6 items-stretch",
                    isFocusMode ? "flex-row h-full" : "flex-col"
                  )}>
                    {/* Controls */}
                    <div className={cn(
                      "glass-panel p-6 rounded-3xl space-y-6 shrink-0",
                      isFocusMode ? "w-80" : "w-full"
                    )}>
                      <div className="flex items-center gap-3">
                        <Zap className="h-5 w-5 text-accent" />
                        <h3 className="font-bold text-sm">AI Rewrite Engine</h3>
                      </div>
                      
                      <div className="space-y-4">
                        <div className="space-y-2">
                          <Label className="text-[10px] font-bold text-muted-foreground uppercase">Optimization Mode</Label>
                          <div className="flex flex-col gap-2">
                            <button 
                              onClick={() => setRewriteMode("concise")}
                              className={cn(
                                "flex items-center justify-between p-3 rounded-xl border transition-all text-left",
                                rewriteMode === "concise" ? "bg-accent/10 border-accent/40 text-accent" : "bg-white/5 border-white/5 text-muted-foreground"
                              )}
                            >
                              <div className="text-xs font-bold">Concise Optmizer</div>
                              {rewriteMode === "concise" && <CheckCircle2 className="h-3 w-3" />}
                            </button>
                            <button 
                              onClick={() => setRewriteMode("full")}
                              className={cn(
                                "flex items-center justify-between p-3 rounded-xl border transition-all text-left",
                                rewriteMode === "full" ? "bg-accent/10 border-accent/40 text-accent" : "bg-white/5 border-white/5 text-muted-foreground"
                              )}
                            >
                              <div className="text-xs font-bold">Full Transformation</div>
                              {rewriteMode === "full" && <CheckCircle2 className="h-3 w-3" />}
                            </button>
                          </div>
                        </div>
                        
                        <Button 
                          className="w-full h-12 bg-accent text-accent-foreground hover:bg-accent/90 rounded-2xl font-bold shadow-xl shadow-accent/20 transition-all hover:scale-[1.02]"
                          onClick={handleRewrite}
                          disabled={isRewriting || !selectedScript}
                        >
                          {isRewriting ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <Languages className="h-4 w-4 mr-2" />}
                          Generate Version
                        </Button>
                      </div>
                    </div>

                    {/* Output Area */}
                    <div className="flex-1 flex flex-col p-8 rounded-3xl bg-black/40 border border-white/5 overflow-y-auto no-scrollbar relative min-h-[400px]">
                      {rewriteStatus && (
                        <Badge className="absolute top-4 right-4 bg-accent/20 text-accent border-accent/30 animate-pulse">
                          {rewriteStatus}
                        </Badge>
                      )}
                      
                      <div className={cn(
                        "leading-relaxed text-foreground/90 prose prose-invert prose-sm max-w-none selection:bg-accent/30",
                        isFocusMode ? "text-lg max-w-4xl mx-auto" : "text-[13px]"
                      )}>
                        {rewrittenContent ? (
                          <ReactMarkdown remarkPlugins={[remarkGfm]}>
                            {rewrittenContent}
                          </ReactMarkdown>
                        ) : (!isRewriting && (
                          <div className="flex flex-col items-center justify-center text-center py-20 h-full w-full text-muted-foreground/20 italic">
                            <Zap className="h-16 w-16 mb-4 opacity-50" />
                            <p>Optimized output will stream here</p>
                          </div>
                        ))}
                      </div>

                      {rewrittenContent && !isRewriting && (
                          <div className="mt-auto pt-8 flex gap-3">
                            <Button 
                              variant="outline" 
                              className="bg-white/5 border-white/10 hover:bg-white/10 rounded-xl gap-2 flex-1"
                              onClick={() => navigator.clipboard.writeText(rewrittenContent)}
                            >
                              <Copy className="h-4 w-4" /> Copy
                            </Button>
                            <Button 
                              className="bg-accent text-accent-foreground hover:bg-accent/90 rounded-xl gap-2 flex-1 font-bold"
                              onClick={handleSaveOptimizedVersion}
                              disabled={isRewriting}
                            >
                              <Save className="h-4 w-4" /> Save to Library
                            </Button>
                          </div>
                      )}
                    </div>
                  </div>
                </div>
              )}
            </div>
          </div>
          
          {/* Footer Controls */}
          <div className="p-4 border-t border-white/5 bg-card/40">
            <div className="flex items-center justify-between p-3 rounded-xl bg-accent/5 border border-accent/10">
              <div className="flex items-center gap-2">
                <Zap className="h-3.5 w-3.5 text-accent animate-pulse" />
                <span className="text-[10px] font-bold tracking-tight">AI Credits: 850 / 1000</span>
              </div>
              <Button variant="link" size="sm" className="h-auto p-0 text-[10px] text-accent font-extrabold uppercase">Upgrade</Button>
            </div>
          </div>
        </section>
      </main>
    </div>
  );
}

// --- Sub-components ---

function ScriptSection({ 
  title, 
  scripts, 
  selectedId, 
  onSelect, 
  onStar,
  isAI = false
}: { 
  title: string; 
  scripts: Script[]; 
  selectedId?: string;
  onSelect: (s: Script) => void;
  onStar: (e: React.MouseEvent, id: string, status: boolean) => void;
  isAI?: boolean;
}) {
  if (scripts.length === 0) return null;

  return (
    <div className="space-y-2">
      <h3 className={cn(
        "text-[10px] uppercase tracking-widest px-2 font-black flex items-center gap-2",
        isAI ? "text-accent/70" : "text-muted-foreground/50"
      )}>
        {isAI ? <Sparkles className="h-2.5 w-2.5" /> : <ListFilter className="h-2.5 w-2.5" />}
        {title}
      </h3>
      <div className="space-y-1">
        {scripts.map((script) => (
          <div key={script.id} className="group relative">
            <button
              onClick={() => onSelect(script)}
              className={cn(
                "w-full text-left p-3 rounded-xl transition-all duration-200 relative overflow-hidden",
                selectedId === script.id 
                  ? "bg-accent/10 border border-accent/20" 
                  : "hover:bg-white/5 border border-transparent"
              )}
            >
              <div className="flex items-start justify-between mb-1">
                <h3 className={cn(
                  "text-sm font-medium truncate pr-8",
                  selectedId === script.id ? "text-accent" : "text-foreground"
                )}>
                  {script.title}
                </h3>
                {script.is_top_script && (
                  <Star className="h-3 w-3 text-accent fill-accent shrink-0 mt-0.5" />
                )}
              </div>
              <p className="text-[11px] text-muted-foreground line-clamp-1 italic font-mono mb-2">
                {script.hook || "No hook defined"}
              </p>
              <div className="flex items-center justify-between">
                <Badge variant="outline" className="text-[9px] px-1.5 py-0 border-white/10 text-muted-foreground bg-white/5 uppercase tracking-tighter">
                  {script.category}
                </Badge>
                {!isAI && (
                   <div className="flex items-center gap-2 text-[10px] text-muted-foreground/60">
                    <div className="flex items-center gap-0.5">
                      <Eye className="h-2.5 w-2.5" />
                      {script.views > 1000 ? (script.views/1000).toFixed(1) + 'K' : script.views}
                    </div>
                  </div>
                )}
              </div>
            </button>

            {/* Hover Actions */}
            <div className="absolute right-2 top-2 flex opacity-0 group-hover:opacity-100 items-center gap-1 bg-background/80 backdrop-blur-sm p-1 rounded-lg border border-white/10 shadow-xl z-20 transition-all scale-95 group-hover:scale-100 pointer-events-none group-hover:pointer-events-auto">
               <Button 
                size="icon" 
                variant="ghost" 
                className="h-7 w-7 rounded-md hover:bg-accent/10 hover:text-accent"
                onClick={(e) => { e.stopPropagation(); navigator.clipboard.writeText(script.content); }}
                title="Copy Script"
              >
                <Copy className="h-3.5 w-3.5" />
              </Button>
              <Link href={`/scripts/new/draft?id=${script.id}`} passHref>
                <Button 
                  size="icon" 
                  variant="ghost" 
                  className="h-7 w-7 rounded-md hover:bg-white/10"
                  onClick={(e) => e.stopPropagation()}
                  title="Edit Script"
                >
                  <Pencil className="h-3.5 w-3.5" />
                </Button>
              </Link>
              <Button 
                size="icon" 
                variant="ghost" 
                className={cn(
                  "h-7 w-7 rounded-md transition-all",
                  script.is_top_script ? "text-accent !bg-accent/10" : "hover:bg-accent/10 hover:text-accent"
                )}
                onClick={(e) => onStar(e, script.id, script.is_top_script)}
                title="Toggle Top Script"
              >
                <Star className={cn("h-3.5 w-3.5", script.is_top_script && "fill-accent")} />
              </Button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
