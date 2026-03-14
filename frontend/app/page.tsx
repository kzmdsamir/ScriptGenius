"use client";

import { useEffect, useState } from "react";
import { Plus, Search, FileText, TrendingUp, Eye } from "lucide-react";
import Link from "next/link";
import { Sidebar } from "@/components/Sidebar";
import { ScriptCard } from "@/components/ScriptCard";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { supabase } from "@/lib/supabase";

interface Script {
  id: string;
  title: string;
  hook: string;
  category: string;
  performance_score: number;
  views: number;
  engagement_rate: number;
  created_at: string;
}

export default function Dashboard() {
  const [scripts, setScripts] = useState<Script[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState("");

  useEffect(() => {
    fetchScripts();
  }, []);

  const fetchScripts = async () => {
    try {
      const { data, error } = await supabase
        .from("scripts")
        .select("*")
        .order("created_at", { ascending: false });

      if (error) throw error;
      setScripts(data || []);
    } catch (error) {
      console.error("Error fetching scripts:", error);
    } finally {
      setLoading(false);
    }
  };

  const filteredScripts = scripts.filter(
    (script) =>
      script.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
      script.category?.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const totalScripts = scripts.length;
  const avgScore = scripts.length > 0
    ? Math.round(scripts.reduce((acc, s) => acc + s.performance_score, 0) / scripts.length)
    : 0;
  const totalViews = scripts.reduce((acc, s) => acc + s.views, 0);

  return (
    <div className="flex">
      <Sidebar />
      <main className="flex-1 overflow-y-auto">
        <div className="container mx-auto max-w-6xl p-8">
          <div className="mb-8 flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold">Dashboard</h1>
              <p className="text-muted-foreground">Manage and analyze your video scripts</p>
            </div>
            <Link href="/scripts/new">
              <Button>
                <Plus className="mr-2 h-4 w-4" /> Add Script
              </Button>
            </Link>
          </div>

          <div className="mb-8 grid gap-4 md:grid-cols-3">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between pb-2">
                <CardTitle className="text-sm font-medium">Total Scripts</CardTitle>
                <FileText className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">{totalScripts}</div>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="flex flex-row items-center justify-between pb-2">
                <CardTitle className="text-sm font-medium">Avg Performance</CardTitle>
                <TrendingUp className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">{avgScore}</div>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="flex flex-row items-center justify-between pb-2">
                <CardTitle className="text-sm font-medium">Total Views</CardTitle>
                <Eye className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">
                  {totalViews >= 1000000
                    ? (totalViews / 1000000).toFixed(1) + "M"
                    : totalViews >= 1000
                    ? (totalViews / 1000).toFixed(1) + "K"
                    : totalViews}
                </div>
              </CardContent>
            </Card>
          </div>

          <div className="mb-6">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
              <Input
                placeholder="Search scripts by title or category..."
                className="pl-10"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
              />
            </div>
          </div>

          {loading ? (
            <div className="text-center py-12 text-muted-foreground">Loading scripts...</div>
          ) : filteredScripts.length === 0 ? (
            <div className="text-center py-12">
              <p className="text-muted-foreground mb-4">
                {searchQuery ? "No scripts found matching your search" : "No scripts yet"}
              </p>
              <Link href="/scripts/new">
                <Button variant="outline">Add your first script</Button>
              </Link>
            </div>
          ) : (
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {filteredScripts.map((script) => (
                <ScriptCard key={script.id} script={script} />
              ))}
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
