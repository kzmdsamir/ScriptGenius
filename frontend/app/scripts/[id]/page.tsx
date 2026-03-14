"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { ArrowLeft, Loader2, Trash2 } from "lucide-react";
import Link from "next/link";
import { Sidebar } from "@/components/Sidebar";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { supabase } from "@/lib/supabase";

const categories = [
  "Educational",
  "Entertainment",
  "Tutorial",
  "Review",
  "Vlog",
  "How-to",
  "News",
  "Other",
];

interface Script {
  id: string;
  title: string;
  content: string;
  hook: string;
  category: string;
  performance_score: number;
  views: number;
  engagement_rate: number;
  created_at: string;
}

export default function ScriptDetailPage() {
  const params = useParams();
  const router = useRouter();
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [script, setScript] = useState<Script | null>(null);
  const [formData, setFormData] = useState({
    title: "",
    content: "",
    hook: "",
    category: "Educational",
    performance_score: 50,
    views: 0,
    engagement_rate: 0.05,
  });

  useEffect(() => {
    if (params.id) {
      fetchScript();
    }
  }, [params.id]);

  const fetchScript = async () => {
    try {
      const { data, error } = await supabase
        .from("scripts")
        .select("*")
        .eq("id", params.id)
        .single();

      if (error) throw error;
      setScript(data);
      setFormData({
        title: data.title,
        content: data.content || "",
        hook: data.hook || "",
        category: data.category,
        performance_score: data.performance_score,
        views: data.views,
        engagement_rate: data.engagement_rate,
      });
    } catch (error) {
      console.error("Error fetching script:", error);
    } finally {
      setLoading(false);
    }
  };

  const handleUpdate = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);

    try {
      const { error } = await supabase
        .from("scripts")
        .update({
          title: formData.title,
          content: formData.content,
          hook: formData.hook,
          category: formData.category,
          performance_score: formData.performance_score,
          views: formData.views,
          engagement_rate: formData.engagement_rate,
          updated_at: new Date().toISOString(),
        })
        .eq("id", params.id);

      if (error) throw error;
      router.push("/");
    } catch (error) {
      console.error("Error updating script:", error);
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async () => {
    if (!confirm("Are you sure you want to delete this script?")) return;
    setDeleting(true);

    try {
      const { error } = await supabase.from("scripts").delete().eq("id", params.id);
      if (error) throw error;
      router.push("/");
    } catch (error) {
      console.error("Error deleting script:", error);
    } finally {
      setDeleting(false);
    }
  };

  if (loading) {
    return (
      <div className="flex">
        <Sidebar />
        <main className="flex-1 flex items-center justify-center">
          <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
        </main>
      </div>
    );
  }

  if (!script) {
    return (
      <div className="flex">
        <Sidebar />
        <main className="flex-1 flex items-center justify-center">
          <p>Script not found</p>
        </main>
      </div>
    );
  }

  return (
    <div className="flex">
      <Sidebar />
      <main className="flex-1 overflow-y-auto">
        <div className="container mx-auto max-w-3xl p-8">
          <Link href="/">
            <Button variant="ghost" className="mb-6">
              <ArrowLeft className="mr-2 h-4 w-4" /> Back to Dashboard
            </Button>
          </Link>

          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle>Edit Script</CardTitle>
                <Button variant="destructive" size="sm" onClick={handleDelete} disabled={deleting}>
                  <Trash2 className="mr-2 h-4 w-4" /> Delete
                </Button>
              </div>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleUpdate} className="space-y-6">
                <div className="space-y-2">
                  <Label htmlFor="title">Title</Label>
                  <Input
                    id="title"
                    value={formData.title}
                    onChange={(e) => setFormData({ ...formData, title: e.target.value })}
                    required
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="hook">Hook / Opening</Label>
                  <Textarea
                    id="hook"
                    className="font-mono"
                    rows={4}
                    value={formData.hook}
                    onChange={(e) => setFormData({ ...formData, hook: e.target.value })}
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="content">Full Script Content</Label>
                  <Textarea
                    id="content"
                    className="font-mono min-h-[200px]"
                    value={formData.content}
                    onChange={(e) => setFormData({ ...formData, content: e.target.value })}
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="category">Category</Label>
                  <Select
                    value={formData.category}
                    onValueChange={(value) => setFormData({ ...formData, category: value })}
                  >
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {categories.map((cat) => (
                        <SelectItem key={cat} value={cat}>
                          {cat}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>

                <div className="grid gap-4 md:grid-cols-3">
                  <div className="space-y-2">
                    <Label htmlFor="performance_score">Performance Score</Label>
                    <Input
                      id="performance_score"
                      type="number"
                      min={1}
                      max={100}
                      value={formData.performance_score}
                      onChange={(e) =>
                        setFormData({ ...formData, performance_score: parseInt(e.target.value) || 0 })
                      }
                    />
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="views">Views</Label>
                    <Input
                      id="views"
                      type="number"
                      min={0}
                      value={formData.views}
                      onChange={(e) =>
                        setFormData({ ...formData, views: parseInt(e.target.value) || 0 })
                      }
                    />
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="engagement_rate">Engagement Rate</Label>
                    <Input
                      id="engagement_rate"
                      type="number"
                      step="0.01"
                      min={0}
                      max={1}
                      value={formData.engagement_rate}
                      onChange={(e) =>
                        setFormData({ ...formData, engagement_rate: parseFloat(e.target.value) || 0 })
                      }
                    />
                  </div>
                </div>

                <div className="flex justify-end gap-4">
                  <Button type="button" variant="outline" onClick={() => router.push("/")}>
                    Cancel
                  </Button>
                  <Button type="submit" disabled={saving}>
                    {saving && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                    Save Changes
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>
        </div>
      </main>
    </div>
  );
}
