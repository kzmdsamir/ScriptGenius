"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { ArrowLeft, Loader2 } from "lucide-react";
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

export default function NewScriptPage() {
  const router = useRouter();
  const [loading, setLoading] = useState(false);
  const [formData, setFormData] = useState({
    title: "",
    content: "",
    hook: "",
    category: "Educational",
    performance_score: 50,
    views: 0,
    engagement_rate: 0.05,
  });

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);

    try {
      const { data, error } = await supabase
        .from("scripts")
        .insert([
          {
            title: formData.title,
            content: formData.content,
            hook: formData.hook,
            category: formData.category,
            performance_score: formData.performance_score,
            views: formData.views,
            engagement_rate: formData.engagement_rate,
          },
        ])
        .select();

      if (error) throw error;

      router.push("/");
    } catch (error) {
      console.error("Error creating script:", error);
    } finally {
      setLoading(false);
    }
  };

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
              <CardTitle>Add New Script</CardTitle>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleSubmit} className="space-y-6">
                <div className="space-y-2">
                  <Label htmlFor="title">Title</Label>
                  <Input
                    id="title"
                    placeholder="Enter script title"
                    value={formData.title}
                    onChange={(e) => setFormData({ ...formData, title: e.target.value })}
                    required
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="hook">Hook / Opening</Label>
                  <Textarea
                    id="hook"
                    placeholder="Enter the hook or opening of your script..."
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
                    placeholder="Enter the full script content..."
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
                      <SelectValue placeholder="Select category" />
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
                    <Label htmlFor="performance_score">Performance Score (1-100)</Label>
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
                    <Label htmlFor="engagement_rate">Engagement Rate (0-1)</Label>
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
                  <Button type="submit" disabled={loading}>
                    {loading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                    Save Script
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
