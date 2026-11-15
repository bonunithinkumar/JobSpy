import { Link, Outlet, useLocation } from 'react-router-dom';
import { Briefcase, LayoutDashboard, FileText, Settings, AlignLeft, Bookmark } from 'lucide-react';
import { PageTransition } from './components/ui/PageTransition';

export default function Layout() {
  const location = useLocation();

  const navItems = [
    { name: 'Dashboard', path: '/', icon: LayoutDashboard },
    { name: 'Jobs', path: '/jobs', icon: Briefcase },
    { name: 'Tracker', path: '/tracker', icon: Bookmark },
    { name: 'Projects', path: '/projects', icon: FileText },
    { name: 'JD Analyzer', path: '/analyzer', icon: AlignLeft },
    { name: 'Settings', path: '/settings', icon: Settings },
  ];

  return (
    <div className="flex h-screen bg-bg overflow-hidden">
      {/* Sidebar */}
      <aside className="w-64 bg-surface-alt border-r border-border flex flex-col transition-all duration-300">
        <div className="h-16 flex items-center px-6 border-b border-border">
          <span className="text-xl font-bold tracking-tight text-accent">JobSPY</span>
        </div>

        <div className="flex-1 overflow-y-auto py-6 px-4">
          <nav className="space-y-1">
            {navItems.map((item) => {
              const Icon = item.icon;
              const isActive = location.pathname === item.path ||
                (item.path !== '/' && location.pathname.startsWith(item.path));

              return (
                <Link
                  key={item.name}
                  to={item.path}
                  className={`flex items-center px-3 py-2.5 rounded-lg text-sm font-medium transition-colors duration-200 ${isActive
                      ? 'bg-surface text-accent shadow-sm border border-border/50'
                      : 'text-text-muted hover:bg-surface-alt/80 hover:text-text'
                    }`}
                >
                  <Icon className={`flex-shrink-0 w-5 h-5 mr-3 ${isActive ? 'text-accent' : 'text-text-muted'}`} />
                  {item.name}
                </Link>
              );
            })}
          </nav>
        </div>

        <div className="p-4 border-t border-border">
          <div className="text-xs text-text-muted text-center">
            JobSPY Tailoring Engine
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 flex flex-col min-w-0 overflow-hidden">
        <div className="flex-1 overflow-y-auto p-6 md:p-8">
          <div className="max-w-6xl mx-auto">
            <PageTransition key={location.pathname}>
              <Outlet />
            </PageTransition>
          </div>
        </div>
      </main>
    </div>
  );
}
