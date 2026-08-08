import { NavLink, useNavigate } from 'react-router-dom';
import {
  MessageSquare, Package, Ticket, Settings, LogOut,
  ChevronRight, Zap, LayoutDashboard, Users, BarChart3,
  PlusCircle
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { Conversation } from '../../types';

interface SidebarProps {
  conversations?: Conversation[];
  activeConversationId?: number;
  onNewConversation?: () => void;
  onSelectConversation?: (id: number) => void;
}

export function Sidebar({
  conversations = [],
  activeConversationId,
  onNewConversation,
  onSelectConversation,
}: SidebarProps) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const isAdmin = user?.role === 'admin';

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  return (
    <aside className="w-64 h-screen flex flex-col bg-slate-900 border-r border-slate-800 shrink-0">
      {/* Logo */}
      <div className="px-4 py-5 border-b border-slate-800">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 bg-brand-600 rounded-lg flex items-center justify-center">
            <Zap className="w-4.5 h-4.5 text-white" size={18} />
          </div>
          <div>
            <h1 className="text-sm font-bold text-white">SupportFlow AI</h1>
            <p className="text-xs text-slate-500">AI Customer Support</p>
          </div>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
        {isAdmin ? (
          <>
            <p className="px-3 text-xs font-medium text-slate-500 uppercase tracking-wider mb-2">Admin</p>
            <NavLink
              to="/admin"
              end
              className={({ isActive }) => isActive ? 'sidebar-link-active' : 'sidebar-link'}
            >
              <LayoutDashboard size={16} />
              Dashboard
            </NavLink>
            <NavLink
              to="/admin/conversations"
              className={({ isActive }) => isActive ? 'sidebar-link-active' : 'sidebar-link'}
            >
              <MessageSquare size={16} />
              Conversations
            </NavLink>
            <NavLink
              to="/admin/tickets"
              className={({ isActive }) => isActive ? 'sidebar-link-active' : 'sidebar-link'}
            >
              <Ticket size={16} />
              Support Tickets
            </NavLink>
          </>
        ) : (
          <>
            {/* New Conversation */}
            <button
              onClick={onNewConversation}
              className="w-full flex items-center gap-2 px-3 py-2 text-sm text-brand-400 hover:text-brand-300 hover:bg-brand-950/50 rounded-lg transition-all duration-150 mb-2"
            >
              <PlusCircle size={16} />
              New Conversation
            </button>

            {/* Conversation History */}
            {conversations.length > 0 && (
              <div className="mb-2">
                <p className="px-3 text-xs font-medium text-slate-500 uppercase tracking-wider mb-1">Recent</p>
                <div className="space-y-0.5 max-h-48 overflow-y-auto">
                  {conversations.slice(0, 8).map((conv) => (
                    <button
                      key={conv.id}
                      onClick={() => onSelectConversation?.(conv.id)}
                      className={`w-full text-left px-3 py-2 rounded-lg text-xs transition-all duration-150 ${
                        activeConversationId === conv.id
                          ? 'bg-brand-950/60 text-brand-300'
                          : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800'
                      }`}
                    >
                      <span className="block truncate">
                        {conv.title || 'New conversation'}
                      </span>
                    </button>
                  ))}
                </div>
              </div>
            )}

            <div className="border-t border-slate-800 pt-2 mt-2">
              <p className="px-3 text-xs font-medium text-slate-500 uppercase tracking-wider mb-1">Menu</p>
              <NavLink
                to="/chat"
                className={({ isActive }) => isActive ? 'sidebar-link-active' : 'sidebar-link'}
              >
                <MessageSquare size={16} />
                Chat
              </NavLink>
              <NavLink
                to="/orders"
                className={({ isActive }) => isActive ? 'sidebar-link-active' : 'sidebar-link'}
              >
                <Package size={16} />
                My Orders
              </NavLink>
              <NavLink
                to="/tickets"
                className={({ isActive }) => isActive ? 'sidebar-link-active' : 'sidebar-link'}
              >
                <Ticket size={16} />
                Support Tickets
              </NavLink>
            </div>
          </>
        )}
      </nav>

      {/* User Footer */}
      <div className="px-3 py-4 border-t border-slate-800">
        <div className="flex items-center gap-3 px-3 py-2 mb-1 rounded-lg bg-slate-800/50">
          <div className="w-8 h-8 rounded-full bg-brand-800 flex items-center justify-center text-brand-200 text-sm font-semibold shrink-0">
            {user?.name?.charAt(0).toUpperCase()}
          </div>
          <div className="min-w-0">
            <p className="text-sm font-medium text-slate-200 truncate">{user?.name}</p>
            <p className="text-xs text-slate-500 truncate">{user?.role}</p>
          </div>
        </div>
        <button onClick={handleLogout} className="sidebar-link w-full text-red-400 hover:text-red-300 hover:bg-red-950/30">
          <LogOut size={16} />
          Sign Out
        </button>
      </div>
    </aside>
  );
}
