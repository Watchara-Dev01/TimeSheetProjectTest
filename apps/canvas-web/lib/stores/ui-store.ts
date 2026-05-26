import { create } from "zustand";

interface UIState {
  isSidebarOpen: boolean;
  agentStatus: "idle" | "thinking" | "auditing" | "drafting" | "done";
  toggleSidebar: () => void;
  setAgentStatus: (status: UIState["agentStatus"]) => void;
}

export const useUIStore = create<UIState>((set) => ({
  isSidebarOpen: true,
  agentStatus: "idle",
  toggleSidebar: () => set((state) => ({ isSidebarOpen: !state.isSidebarOpen })),
  setAgentStatus: (status) => set({ agentStatus: status }),
}));
