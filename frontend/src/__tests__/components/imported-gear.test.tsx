import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import GearEditor from "@/components/features/build/GearEditor";

vi.mock("@tanstack/react-query", () => ({ useQuery: () => ({ data: undefined }) }));

describe("imported equipment", () => {
  it("shows both rings, the main weapon, and otherwise unsupported idol details", () => {
    render(<GearEditor readOnly onChange={vi.fn()} gear={[
      { slot: "ring", item_name: "Silver Ring", rarity: "magic", _raw: { id: "ring1" } },
      { slot: "ring", item_name: "Gold Ring", rarity: "magic", _raw: { id: "ring2" } },
      { slot: "weapon", item_name: "Great Sword", rarity: "rare", _raw: { id: "weapon" } },
      { slot: "idol_1x2", item_name: "Humble Idol", _raw: { id: "idol", x: 3, y: 4 },
        affixes: [{ name: "Added Health", tier: 1, sealed: false }] },
    ]} />);
    expect(screen.getAllByText("Silver Ring")).toHaveLength(2);
    expect(screen.getAllByText("Gold Ring")).toHaveLength(2);
    expect(screen.getAllByText("Great Sword")).toHaveLength(2);
    expect(screen.getByText("Humble Idol")).toBeInTheDocument();
    expect(screen.getByText("Added Health · T1")).toBeInTheDocument();
    expect(screen.getByText(/Rolled stat values are not calculated/)).toBeInTheDocument();
  });
});
