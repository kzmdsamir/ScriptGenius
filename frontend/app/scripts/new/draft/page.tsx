"use client";

import { useState, useEffect, Suspense } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { 
  ArrowLeft, Loader2, Sparkles, Zap, 
  FileText, BookOpen, Clock, 
  GraduationCap, PlayCircle, 
  Save, Eye, ListOrdered, CheckCircle2,
  Trash2, AlertTriangle
} from "lucide-react";
import { 
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
  DialogFooter
} from "@/components/ui/dialog";
import Link from "next/link";
import { Sidebar } from "@/components/Sidebar";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";
import { supabase } from "@/lib/supabase";
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

const categories = [
  "Educational", "Entertainment", "Tutorial", "Review", "Vlog", "How-to", "News", "Other",
];

export default function DraftScriptPage() {
  return (
    <Suspense fallback={<div className="h-screen bg-background flex items-center justify-center"><Loader2 className="animate-spin text-accent" /></div>}>
      <DraftScriptContent />
    </Suspense>
  );
}

function DraftScriptContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const scriptId = searchParams.get("id");
  
  const [loading, setLoading] = useState(false);
  const [isDeleting, setIsDeleting] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [isInitializing, setIsInitializing] = useState(!!scriptId);

  // Manual Editor State
  const [manualData, setManualData] = useState({
    title: "",
    category: "Educational",
    hook: "",
    intro: "",
    body: "",
    cta: "",
    notes: "",
  });

  // Fetch for edit mode
  useEffect(() => {
    if (scriptId) {
      fetchScriptForEdit(scriptId);
    }
  }, [scriptId]);

  const fetchScriptForEdit = async (id: string) => {
    try {
      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/v1/scripts/${id}`, {
        headers: {
          'X-API-Key': process.env.NEXT_PUBLIC_API_KEY || ''
        }
      });
      if (!response.ok) throw new Error("Fetch failed");
      const data = await response.json();
      if (data) {
        // Simple parser for the markdown sections
        const content = data.content || "";
        const sections: any = {
           title: data.title,
           category: data.category || "Educational",
           hook: "",
           intro: "",
           body: "",
           cta: "",
           notes: ""
        };

        const hookMatch = content.match(/## Hook\n([\s\S]*?)(?=\n\n##|$)/);
        const introMatch = content.match(/## Introduction\n([\s\S]*?)(?=\n\n##|$)/);
        const bodyMatch = content.match(/## Main Content\n([\s\S]*?)(?=\n\n##|$)/);
        const ctaMatch = content.match(/## Call to Action\n([\s\S]*?)(?=\n\n##|$)/);
        const notesMatch = content.match(/## Additional Notes\n([\s\S]*?)(?=\n\n##|$)/);

        sections.hook = hookMatch ? hookMatch[1].trim() : "";
        sections.intro = introMatch ? introMatch[1].trim() : "";
        sections.body = bodyMatch ? bodyMatch[1].trim() : content.trim(); // Fallback if no sections
        sections.cta = ctaMatch ? ctaMatch[1].trim() : "";
        sections.notes = notesMatch ? notesMatch[1].trim() : "";

        setManualData(sections);
      }
    } catch (e) {
      console.error("Fetch script error:", e);
    } finally {
      setIsInitializing(false);
    }
  };

  // Derived Values
  const fullContent = `## Hook\n${manualData.hook}\n\n## Introduction\n${manualData.intro}\n\n## Main Content\n${manualData.body}\n\n## Call to Action\n${manualData.cta}${manualData.notes ? `\n\n## Additional Notes\n${manualData.notes}` : ''}`;
  
  const wordCount = fullContent.split(/\s+/).filter(w => w.length > 0).length;
  const estimatedDuration = Math.ceil(wordCount / 150); // minutes

  const handleManualSave = async () => {
    if (!manualData.title || !manualData.body) return;
    setLoading(true);

    try {
      if (scriptId) {
        // Update existing via PATCH
        const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/v1/scripts/${scriptId}`, {
          method: 'PATCH',
          headers: {
            'Content-Type': 'application/json',
            'X-API-Key': process.env.NEXT_PUBLIC_API_KEY || ''
          },
          body: JSON.stringify({
            title: manualData.title,
            content: fullContent,
            category: manualData.category
          })
        });
        if (!response.ok) throw new Error("Update failed");
      } else {
        // Insert new via POST
        const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/v1/scripts`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'X-API-Key': process.env.NEXT_PUBLIC_API_KEY || ''
          },
          body: JSON.stringify({
            title: manualData.title,
            content: fullContent,
            category: manualData.category,
            source: 'manual'
          })
        });
        if (!response.ok) throw new Error("Insert failed");
      }
      localStorage.removeItem('draft_script');
      router.push("/");
    } catch (error) {
      console.error("Error creating script:", error);
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async () => {
    if (!scriptId) return;
    setIsDeleting(true);
    try {
      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/v1/scripts/${scriptId}`, {
        method: 'DELETE',
        headers: {
          'X-API-Key': process.env.NEXT_PUBLIC_API_KEY || ''
        }
      });
      if (!response.ok) throw new Error("Delete failed");
      router.push("/");
    } catch (e) {
      console.error("Delete script error:", e);
    } finally {
      setIsDeleting(false);
    }
  };

  return (
    <div className="flex h-screen bg-background text-foreground overflow-hidden">
      <Sidebar />
      <main className="flex-1 flex flex-col relative">
        <header className="h-16 border-b border-white/5 flex items-center justify-between px-8 bg-card/20 backdrop-blur-xl z-10">
          <div className="flex items-center gap-6">
            <Link href="/">
              <Button variant="ghost" size="sm" className="text-muted-foreground hover:text-foreground">
                <ArrowLeft className="mr-2 h-4 w-4" /> Dashboard
              </Button>
            </Link>
            <div className="h-4 w-[1px] bg-white/10" />
            <h1 className="font-bold flex items-center gap-2">
              <FileText className="h-5 w-5 text-accent" />
              Manual Script Draft
            </h1>
          </div>

          <div className="flex items-center gap-4">
            <div className="flex items-center gap-6 mr-4 text-[11px] text-muted-foreground/60 font-mono border-r border-white/5 pr-6">
              <span className="flex items-center gap-1.5"><ListOrdered className="h-3 w-3" /> {wordCount} words</span>
              <span className="flex items-center gap-1.5"><Clock className="h-3 w-3" /> ~{estimatedDuration}m video</span>
              <span className="flex items-center gap-1.5 text-accent/50">
                {isSaving ? <Loader2 className="h-3 w-3 animate-spin" /> : <CheckCircle2 className="h-3 w-3" />}
                {isSaving ? "Saving..." : "Drafting"}
              </span>
            </div>
            <Button 
              onClick={handleManualSave} 
              className="bg-accent text-accent-foreground hover:bg-accent/90 font-bold px-6 shadow-xl shadow-accent/20"
              disabled={loading || !manualData.title || !manualData.body}
            >
              {loading ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <Save className="h-4 w-4 mr-2" />}
              {scriptId ? "Update Script" : "Publish Script"}
            </Button>
          </div>
        </header>

        <div className="flex-1 overflow-hidden p-8">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 h-full">
            {/* Editor Column */}
            <div className="flex flex-col gap-6 overflow-y-auto pr-4 no-scrollbar pb-20">
              <div className="space-y-4">
                <Label className="text-xs uppercase tracking-widest text-muted-foreground/60 font-bold">Base Metadata</Label>
                <div className="grid grid-cols-3 gap-4">
                  <div className="col-span-2 space-y-2">
                    <Input 
                      placeholder="Untitled Script"
                      className="text-xl font-bold bg-white/5 border-white/10 h-12 focus-visible:ring-accent/50"
                      value={manualData.title}
                      onChange={(e) => setManualData({...manualData, title: e.target.value})}
                    />
                  </div>
                  <Select 
                    value={manualData.category}
                    onValueChange={(v) => setManualData({...manualData, category: v})}
                  >
                    <SelectTrigger className="bg-white/5 border-white/10 h-12">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {categories.map(c => <SelectItem key={c} value={c}>{c}</SelectItem>)}
                    </SelectContent>
                  </Select>
                </div>
              </div>

              <SectionArea 
                label="Hook / Opening" 
                icon={<Sparkles className="h-4 w-4 text-accent" />}
                placeholder="Grab attention in the first 3 seconds..."
                value={manualData.hook}
                onChange={(v: string) => setManualData({...manualData, hook: v})}
              />

              <SectionArea 
                label="Introduction" 
                icon={<GraduationCap className="h-4 w-4 text-blue-400" />}
                placeholder="Set expectations and build authority..."
                value={manualData.intro}
                onChange={(v: string) => setManualData({...manualData, intro: v})}
              />

              <SectionArea 
                label="Main Content (The 'Why' & 'How')" 
                icon={<BookOpen className="h-4 w-4 text-emerald-400" />}
                placeholder="Delivery your value proposition..."
                value={manualData.body}
                onChange={(v: string) => setManualData({...manualData, body: v})}
                rows={12}
              />

              <SectionArea 
                label="Call to Action" 
                icon={<PlayCircle className="h-4 w-4 text-orange-400" />}
                placeholder="Tell them exactly what to do next..."
                value={manualData.cta}
                onChange={(v: string) => setManualData({...manualData, cta: v})}
              />

              <SectionArea 
                label="Confidential Notes" 
                icon={<ListOrdered className="h-4 w-4 text-purple-400" />}
                placeholder="Internal reminders or research links..."
                value={manualData.notes}
                onChange={(v: string) => setManualData({...manualData, notes: v})}
              />

              {scriptId && (
                <div className="pt-6 border-t border-white/5">
                  <Dialog>
                    <DialogTrigger asChild>
                      <Button variant="outline" className="w-full border-red-500/20 bg-red-500/5 text-red-400 hover:bg-red-500/10 hover:border-red-500/40 gap-2 h-12 rounded-2xl">
                        <Trash2 className="h-4 w-4" />
                        Delete Script Permanently
                      </Button>
                    </DialogTrigger>
                    <DialogContent className="bg-card/95 border-white/10 backdrop-blur-xl">
                      <DialogHeader>
                        <DialogTitle className="flex items-center gap-2 text-red-500 font-black italic uppercase">
                          <AlertTriangle className="h-5 w-5" />
                          Danger Zone
                        </DialogTitle>
                        <DialogDescription className="text-muted-foreground pt-4">
                          Are you absolutely sure you want to delete <span className="text-foreground font-bold italic">"{manualData.title}"</span>? 
                          This action is irreversible and will remove all script metadata and research history.
                        </DialogDescription>
                      </DialogHeader>
                      <DialogFooter className="gap-2 sm:gap-0">
                        <Button 
                          variant="ghost" 
                          className="hover:bg-white/5" 
                          onClick={() => {}} // Close logic handled by Radix default
                        >
                          Cancel
                        </Button>
                        <Button 
                          variant="destructive" 
                          className="bg-red-600 hover:bg-red-700 font-bold"
                          onClick={handleDelete}
                          disabled={isDeleting}
                        >
                          {isDeleting ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <Trash2 className="h-4 w-4 mr-2" />}
                          Confirm Deletion
                        </Button>
                      </DialogFooter>
                    </DialogContent>
                  </Dialog>
                </div>
              )}
            </div>

            {/* Preview Column */}
            <div className="bg-card/30 rounded-3xl border border-white/5 flex flex-col overflow-hidden shadow-2xl">
              <div className="flex items-center justify-between px-6 py-4 border-b border-white/5 bg-white/5 backdrop-blur-md">
                <span className="text-xs font-bold uppercase tracking-widest text-muted-foreground flex items-center gap-2">
                   <Eye className="h-3 w-3" /> Live Preview
                </span>
                <Badge variant="outline" className="border-accent/30 text-accent bg-accent/5">Markdown Ready</Badge>
              </div>
              <div className="flex-1 overflow-y-auto p-8 prose prose-invert max-w-none prose-headings:text-accent prose-h2:text-lg prose-h2:border-b prose-h2:border-white/5 prose-h2:pb-2">
                {manualData.title && <h1>{manualData.title}</h1>}
                <ReactMarkdown remarkPlugins={[remarkGfm]}>
                  {fullContent}
                </ReactMarkdown>
              </div>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}

function SectionArea({ label, icon, placeholder, value, onChange, rows = 4 }: any) {
  return (
    <div className="space-y-3 p-5 rounded-2xl bg-white/5 border border-white/5 hover:border-white/10 transition-colors">
      <div className="flex items-center gap-2">
        {icon}
        <Label className="text-sm font-semibold text-muted-foreground/80">{label}</Label>
      </div>
      <Textarea 
        placeholder={placeholder}
        className="bg-transparent border-0 focus-visible:ring-0 p-0 resize-none font-medium leading-relaxed"
        rows={rows}
        value={value}
        onChange={(e) => onChange(e.target.value)}
      />
    </div>
  );
}
