import { act, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import BuildPlannerPage from "@/components/features/build/BuildPlannerPage";

const { update, build } = vi.hoisted(() => ({
  update: vi.fn().mockResolvedValue({ data: {} }),
  build: { slug: "fixture", name: "Mastery fixture", character_class: "Sentinel", mastery: "Paladin",
    level: 40, author: { id: "owner" }, gear: [], skills: [], passive_tree: [1],
    blessings: [], vote_count: 0, view_count: 0, tier: "C", patch_version: "1.5.0", cycle: "5" },
}));
vi.mock("@/hooks", () => ({
  useBuild: () => ({ data: { data: build } }),
  useCreateBuild: () => ({ mutate: vi.fn() }),
  useUpdateBuild: () => ({ mutateAsync: update }),
  useVote: () => ({ mutate: vi.fn() }),
}));
vi.mock("@/store", () => ({ useAuthStore: () => ({ user: { id: "owner" } }) }));
vi.mock("@tanstack/react-query", () => ({ useQuery: () => ({}), useMutation: () => ({}) }));
vi.mock("@/components/features/build/BuildPassiveTree", () => ({ default: () => null }));
vi.mock("@/components/features/build/PassiveProgressBar", () => ({ default: () => null }));
vi.mock("@/components/features/build/SkillSelector", () => ({ default: () => null }));
vi.mock("@/components/features/build/GearEditor", () => ({ default: () => null }));
vi.mock("@/components/blessings/BlessingsPanel", () => ({ default: () => null }));

describe("existing build mastery", () => {
  it("confirms and submits an empty mastery when allocations exist", async () => {
    render(<MemoryRouter initialEntries={["/build/fixture"]}>
      <Routes><Route path="/build/:slug" element={<BuildPlannerPage />} /></Routes>
    </MemoryRouter>);
    fireEvent.click(screen.getByRole("button", { name: "Edit" }));
    fireEvent.change(screen.getByLabelText("Mastery"), { target: { value: "" } });
    expect(screen.getByText("Change Mastery?")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Confirm" }));
    expect(screen.getByLabelText("Mastery")).toHaveValue("");
    await act(async () => {
      fireEvent.click(screen.getByRole("button", { name: "Save Changes" }));
    });
    expect(update).toHaveBeenCalledWith(expect.objectContaining({
      slug: "fixture", payload: expect.objectContaining({ mastery: "" }),
    }));
  });
});
