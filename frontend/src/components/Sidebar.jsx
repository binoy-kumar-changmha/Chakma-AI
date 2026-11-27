import { Database, Languages, Settings, SquarePen, X } from 'lucide-react';

export default function Sidebar({ isOpen, onClose, onNewChat, onOpenTool }) {
  return (
    <>
      {isOpen && (
        <div
          className="fixed inset-0 z-20 bg-black/50 md:hidden"
          onClick={onClose}
          aria-hidden="true"
        />
      )}

      <aside
        aria-label="Sidebar"
        className={`fixed inset-y-0 left-0 z-30 flex flex-col bg-[#171717] border-r border-white/10 transition-all duration-200 md:static ${
          isOpen
            ? 'w-64 translate-x-0 px-3 py-3 opacity-100'
            : 'w-64 -translate-x-full px-3 py-3 md:w-0 md:translate-x-0 md:overflow-hidden md:border-r-0 md:px-0 md:opacity-0 md:pointer-events-none'
        }`}
      >
        <div className="flex items-center justify-between px-2 pb-3">
          <span className="text-xs font-semibold uppercase tracking-wider text-[#9b9b9b]">
            Chakma AI
          </span>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close sidebar"
            className="inline-flex h-8 w-8 items-center justify-center rounded-lg text-[#9b9b9b] hover:bg-[#2a2a2a] hover:text-[#ececec] transition-colors"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <nav className="flex flex-1 flex-col gap-1 overflow-y-auto">
          <button
            type="button"
            onClick={() => {
              onNewChat();
              if (window.innerWidth < 768) onClose();
            }}
            className="mb-2 flex items-center gap-3 rounded-lg bg-[#212121] px-3 py-2.5 text-left text-sm font-medium text-[#ececec] border border-white/10 hover:bg-[#2a2a2a] transition-colors"
          >
            <SquarePen className="h-4 w-4 shrink-0 text-[#ececec]" />
            <span className="truncate">New chat</span>
          </button>

          <button
            type="button"
            onClick={() => {
              onOpenTool('convert');
              if (window.innerWidth < 768) onClose();
            }}
            className="flex items-center gap-3 rounded-lg px-3 py-2.5 text-left text-sm font-medium text-[#ececec] hover:bg-[#212121] transition-colors"
          >
            <Languages className="h-4 w-4 shrink-0 text-[#9b9b9b]" />
            <span className="truncate">Script converter</span>
          </button>

          <button
            type="button"
            onClick={() => {
              onOpenTool('dataset');
              if (window.innerWidth < 768) onClose();
            }}
            className="flex items-center gap-3 rounded-lg px-3 py-2.5 text-left text-sm font-medium text-[#ececec] hover:bg-[#212121] transition-colors"
          >
            <Database className="h-4 w-4 shrink-0 text-[#9b9b9b]" />
            <span className="truncate">Dataset explorer</span>
          </button>

          <button
            type="button"
            onClick={() => {
              onOpenTool('settings');
              if (window.innerWidth < 768) onClose();
            }}
            className="flex items-center gap-3 rounded-lg px-3 py-2.5 text-left text-sm font-medium text-[#ececec] hover:bg-[#212121] transition-colors"
          >
            <Settings className="h-4 w-4 shrink-0 text-[#9b9b9b]" />
            <span className="truncate">Settings</span>
          </button>
        </nav>
      </aside>
    </>
  );
}
