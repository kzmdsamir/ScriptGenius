"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { 
  LayoutDashboard, 
  Sparkles, 
  Settings, 
  History, 
  ShieldCheck,
  Zap,
  Menu
} from "lucide-react";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";

const navItems = [
  { href: "/", label: "Dashboard", icon: LayoutDashboard },
  { href: "/archive", label: "Archive", icon: History },
  { href: "/settings", label: "Settings", icon: Settings },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <div className="flex h-screen w-20 hover:w-64 flex-col border-r border-white/5 bg-card/40 backdrop-blur-xl transition-all duration-500 ease-[cubic-bezier(0.23,1,0.32,1)] group/sidebar z-[100] overflow-hidden">
      {/* Brand */}
      <div className="flex h-16 items-center border-b border-white/5 px-6 gap-3">
        <div className="h-8 w-8 rounded-xl bg-accent flex items-center justify-center shadow-[0_0_20px_rgba(6,182,212,0.4)] shrink-0">
          <Sparkles className="h-5 w-5 text-accent-foreground" />
        </div>
        <span className="text-sm font-black tracking-tighter uppercase opacity-0 group-hover/sidebar:opacity-100 transition-opacity duration-300 italic whitespace-nowrap">
          Script<span className="text-accent">Genius</span>
        </span>
      </div>

      {/* Nav */}
      <div className="flex-1 overflow-y-auto py-6">
        <nav className="space-y-2 px-3">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = pathname === item.href;
            return (
              <Link key={item.href} href={item.href}>
                <Button
                  variant="ghost"
                  className={cn(
                    "w-full justify-start h-11 transition-all duration-200 rounded-xl px-3 overflow-hidden",
                    isActive 
                      ? "bg-accent/10 text-accent border border-accent/20" 
                      : "text-muted-foreground hover:bg-white/5 hover:text-foreground border border-transparent"
                  )}
                >
                  <Icon className={cn("h-5 w-5 shrink-0", isActive ? "text-accent" : "")} />
                  <span className={cn(
                    "ml-3 font-bold text-xs opacity-0 group-hover/sidebar:opacity-100 transition-opacity duration-300 whitespace-nowrap",
                    isActive ? "text-foreground" : ""
                  )}>
                    {item.label}
                  </span>
                </Button>
              </Link>
            );
          })}
        </nav>
      </div>

      {/* Bottom Actions */}
      <div className="p-4 space-y-4">
        <div className="opacity-0 group-hover/sidebar:opacity-100 transition-opacity duration-300">
          <div className="glass-panel p-4 rounded-2xl relative overflow-hidden group border-white/10">
            <div className="absolute top-0 right-0 p-1 opacity-20 group-hover:opacity-100 transition-opacity">
              <Zap className="h-3 w-3 text-accent" />
            </div>
            <div className="text-[10px] font-bold text-muted-foreground mb-2 flex items-center gap-2 uppercase tracking-widest">
              <ShieldCheck className="h-3 w-3 text-accent" />
              Pro Account
            </div>
            <div className="h-1.5 w-full bg-white/5 rounded-full overflow-hidden mb-2">
              <div className="h-full bg-accent w-3/4 rounded-full shadow-[0_0_8px_rgba(6,182,212,0.5)]" />
            </div>
            <p className="text-[9px] text-muted-foreground/70 leading-tight">
              You've used <span className="text-foreground font-bold">75%</span> of your monthly AI credits.
            </p>
          </div>
        </div>
        
        <div className="flex items-center justify-start px-2 py-4 border-t border-white/5 gap-3">
          <div className="h-8 w-8 rounded-full bg-gradient-to-tr from-accent to-emerald-500 shrink-0 shadow-lg" />
          <div className="opacity-0 group-hover/sidebar:opacity-100 transition-opacity duration-300 min-w-0">
            <div className="text-[11px] font-bold truncate">Creator Mode</div>
            <div className="text-[9px] text-muted-foreground truncate italic font-mono">premium_user_01</div>
          </div>
        </div>
      </div>
    </div>
  );
}
