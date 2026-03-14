"use client";

import { useState } from "react";
import { ArrowLeft, Loader2, Sparkles, TrendingUp, Copy, Check, Wand2 } from "lucide-react";
import Link from "next/link";
import { Sidebar } from "@/components/Sidebar";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

interface SimilarScript {
  id: string;
  title: string;
  hook: string;
  category: string;
  performance_score: number;
  views: number;
  similarity: number;
}

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export default function AnalyzePage() {
  const [loading, setLoading] = useState(false);
  const [rewriting, setRewriting] = useState(false);
  const [script, setScript] = useState("");
  const [suggestions, setSuggestions] = useState("");
  const [rewrittenScript, setRewrittenScript] = useState("");
  const [similarScripts, setSimilarScripts] = useState<SimilarScript[]>([]);
  const [copied, setCopied] = useState(false);
  const [copiedRewrite, setCopiedRewrite] = useState(false);

  const handleAnalyze = async () => {
    if (!script.trim()) return;
    setLoading(true);
    setSuggestions("");
    setRewrittenScript("");
    setSimilarScripts([]);

    try {
      const response = await fetch(`${API_URL}/api/analyze`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ content: script, top_k: 5 }),
      });

      if (!response.ok) {
        throw new Error("Analysis failed");
      }

      const data = await response.json();
      setSuggestions(data.suggestions);
      setSimilarScripts(data.similar_scripts);
    } catch (error) {
      console.error("Error analyzing script:", error);
      setSuggestions("Failed to analyze script. Please make sure the backend is running.");
    } finally {
      setLoading(false);
    }
  };

  const handleRewrite = async () => {
    if (!script.trim()) return;
    setRewriting(true);

    try {
      const response = await fetch(`${API_URL}/api/rewrite`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ content: script, top_k: 3 }),
      });

      if (!response.ok) {
        throw new Error("Rewrite failed");
      }

      const data = await response.json();
      setRewrittenScript(data.rewritten_script);
      if (data.similar_scripts && data.similar_scripts.length > 0) {
        setSimilarScripts(data.similar_scripts);
      }
    } catch (error) {
      console.error("Error rewriting script:", error);
      setRewrittenScript("Failed to rewrite script. Please make sure the backend is running.");
    } finally {
      setRewriting(false);
    }
  };

  const copyToClipboard = (text: string, type: "suggestions" | "rewrite") => {
    navigator.clipboard.writeText(text);
    if (type === "suggestions") {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } else {
      setCopiedRewrite(true);
      setTimeout(() => setCopiedRewrite(false), 2000);
    }
  };

  return (
    <div className="flex">
      <Sidebar />
      <main className="flex-1 overflow-y-auto">
        <div className="container mx-auto max-w-6xl p-8">
          <Link href="/">
            <Button variant="ghost" className="mb-6">
              <ArrowLeft className="mr-2 h-4 w-4" /> Back to Dashboard
            </Button>
          </Link>

          <div className="mb-8">
            <h1 className="text-3xl font-bold flex items-center gap-2">
              <Sparkles className="h-8 w-8 text-accent" />
              Script Optimizer
            </h1>
            <p className="text-muted-foreground mt-1">
              Compare your script against high-performing scripts and get AI-powered improvements
            </p>
          </div>

          <div className="grid gap-8 lg:grid-cols-2">
            <div className="space-y-4">
              <Card>
                <CardHeader>
                  <CardTitle>Your Script</CardTitle>
                </CardHeader>
                <CardContent>
                  <Textarea
                    placeholder="Paste your script or hook here to analyze and optimize..."
                    className="font-mono min-h-[250px]"
                    value={script}
                    onChange={(e) => setScript(e.target.value)}
                  />
                  <div className="flex gap-3 mt-4">
                    <Button
                      className="flex-1"
                      onClick={handleAnalyze}
                      disabled={loading || !script.trim()}
                    >
                      {loading ? (
                        <>
                          <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                          Analyzing...
                        </>
                      ) : (
                        <>
                          <Sparkles className="mr-2 h-4 w-4" />
                          Analyze & Get Suggestions
                        </>
                      )}
                    </Button>
                    <Button
                      variant="secondary"
                      onClick={handleRewrite}
                      disabled={rewriting || !script.trim()}
                    >
                      {rewriting ? (
                        <Loader2 className="h-4 w-4 animate-spin" />
                      ) : (
                        <>
                          <Wand2 className="mr-2 h-4 w-4" />
                          Rewrite with AI
                        </>
                      )}
                    </Button>
                  </div>
                </CardContent>
              </Card>
            </div>

            <div className="space-y-4">
              {rewrittenScript && (
                <Card className="border-accent/50 bg-accent/5">
                  <CardHeader>
                    <div className="flex items-center justify-between">
                      <CardTitle className="flex items-center gap-2">
                        <Wand2 className="h-5 w-5 text-accent" />
                        AI Rewritten Script
                      </CardTitle>
                      <Button variant="ghost" size="sm" onClick={() => copyToClipboard(rewrittenScript, "rewrite")}>
                        {copiedRewrite ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
                      </Button>
                    </div>
                  </CardHeader>
                  <CardContent>
                    <pre className="whitespace-pre-wrap font-sans text-sm bg-background p-4 rounded-lg border max-h-[300px] overflow-y-auto">
                      {rewrittenScript}
                    </pre>
                  </CardContent>
                </Card>
              )}

              {suggestions && (
                <Card>
                  <CardHeader>
                    <div className="flex items-center justify-between">
                      <CardTitle>AI Suggestions</CardTitle>
                      <Button variant="ghost" size="sm" onClick={() => copyToClipboard(suggestions, "suggestions")}>
                        {copied ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
                      </Button>
                    </div>
                  </CardHeader>
                  <CardContent>
                    <pre className="whitespace-pre-wrap font-sans text-sm max-h-[300px] overflow-y-auto">{suggestions}</pre>
                  </CardContent>
                </Card>
              )}

              {similarScripts.length > 0 && (
                <Card>
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <TrendingUp className="h-5 w-5 text-accent" />
                      Similar High-Performing Scripts
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    {similarScripts.map((s) => (
                      <div
                        key={s.id}
                        className="rounded-lg border p-4 hover:border-primary/50 transition-colors"
                      >
                        <div className="flex items-start justify-between mb-2">
                          <div>
                            <h4 className="font-medium">{s.title}</h4>
                            <span className="text-xs text-muted-foreground">{s.category}</span>
                          </div>
                          <div className="flex items-center gap-1 text-accent">
                            <span className="text-sm font-bold">
                              {(s.similarity * 100).toFixed(0)}%
                            </span>
                          </div>
                        </div>
                        <p className="text-sm text-muted-foreground line-clamp-2 font-mono">
                          {s.hook}
                        </p>
                        <div className="mt-2 flex items-center gap-4 text-xs text-muted-foreground">
                          <span>Score: {s.performance_score}</span>
                          <span>
                            Views:{" "}
                            {s.views >= 1000000
                              ? (s.views / 1000000).toFixed(1) + "M"
                              : s.views >= 1000
                              ? (s.views / 1000).toFixed(1) + "K"
                              : s.views}
                          </span>
                        </div>
                      </div>
                    ))}
                  </CardContent>
                </Card>
              )}

              {!suggestions && !rewrittenScript && !loading && !rewriting && (
                <Card>
                  <CardContent className="py-12 text-center text-muted-foreground">
                    <Sparkles className="mx-auto h-12 w-12 opacity-50 mb-4" />
                    <p>Enter a script and click Analyze or Rewrite</p>
                    <p className="text-sm mt-2">Get suggestions or let AI rewrite it based on viral patterns</p>
                  </CardContent>
                </Card>
              )}
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
