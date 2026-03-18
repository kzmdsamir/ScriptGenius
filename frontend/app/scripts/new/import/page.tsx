"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { 
  ArrowLeft, Loader2, Zap, 
  Youtube, PlayCircle, 
  CheckCircle2
} from "lucide-react";
import Link from "next/link";
import { Sidebar } from "@/components/Sidebar";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export default function ImportScriptPage() {
  const router = useRouter();
  const [loading, setLoading] = useState(false);
  const [youtubeUrls, setYoutubeUrls] = useState("");
  const [ingestStatus, setIngestStatus] = useState<"idle" | "processing" | "success" | "error">("idle");

  const handleYoutubeIngest = async () => {
    if (!youtubeUrls.trim()) return;
    setLoading(true);
    setIngestStatus("processing");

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

      if (!response.ok) throw new Error("Ingestion error");
      setIngestStatus("success");
      setTimeout(() => router.push("/"), 2000);
    } catch (error) {
      console.error("Ingestion error:", error);
      setIngestStatus("error");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex h-screen bg-background text-foreground overflow-hidden">
      <Sidebar />
      <main className="flex-1 flex flex-col relative justify-center items-center p-8">
        <Link href="/" className="absolute top-8 left-8">
          <Button variant="ghost" size="sm" className="text-muted-foreground hover:text-foreground">
            <ArrowLeft className="mr-2 h-4 w-4" /> Dashboard
          </Button>
        </Link>

        <Card className="w-full max-w-2xl bg-card/40 border-white/5 backdrop-blur-2xl shadow-2xl relative overflow-hidden">
          <div className="absolute top-0 left-0 w-full h-1 bg-accent/20" />
          <CardHeader className="text-center">
            <div className="mx-auto w-16 h-16 rounded-3xl bg-accent/10 flex items-center justify-center mb-4 ring-1 ring-accent/20 shadow-inner">
              <Youtube className="h-8 w-8 text-accent" />
            </div>
            <CardTitle className="text-2xl font-bold">Import from YouTube</CardTitle>
          </CardHeader>
          <CardContent className="space-y-6 pt-0">
            <div className="space-y-3">
              <Label className="text-muted-foreground">Video URLs (One per line)</Label>
              <Textarea 
                placeholder="https://youtube.com/watch?v=...&#10;https://youtube.com/watch?v=..."
                className="min-h-[200px] bg-white/5 border-white/10 focus-visible:ring-accent/50 font-mono text-sm leading-relaxed"
                value={youtubeUrls}
                onChange={(e) => setYoutubeUrls(e.target.value)}
              />
            </div>

            <Button 
              className="w-full h-12 bg-accent text-accent-foreground hover:bg-accent/90 font-bold text-lg"
              disabled={loading || !youtubeUrls.trim()}
              onClick={handleYoutubeIngest}
            >
              {loading ? (
                <div className="flex items-center gap-3">
                  <Loader2 className="h-5 w-5 animate-spin" />
                  <span>Processing your scripts...</span>
                </div>
              ) : (
                <div className="flex items-center gap-3">
                  <PlayCircle className="h-5 w-5" />
                  <span>Start High-Speed Import</span>
                </div>
              )}
            </Button>

            {ingestStatus === "success" && (
              <div className="flex items-center justify-center gap-2 text-emerald-400 font-bold bg-emerald-500/10 py-3 rounded-xl border border-emerald-500/20 animate-in fade-in slide-in-from-top-2">
                <CheckCircle2 className="h-5 w-5" /> Ingestion Queued Successfully!
              </div>
            )}
            
            {ingestStatus === "error" && (
              <div className="text-red-400 text-center text-sm font-medium">
                Ops! Something went wrong. Please check your URLs and try again.
              </div>
            )}
          </CardContent>
        </Card>
      </main>
    </div>
  );
}
