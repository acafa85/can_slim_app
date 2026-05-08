import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, fireEvent, act } from "@testing-library/react";
import { EarningsSearchBar } from "../EarningsSearchBar";

// Mock the LanguageContext
vi.mock("@/context/LanguageContext", () => ({
  useLanguage: () => ({
    language: "es" as const,
    setLanguage: vi.fn(),
    t: (key: string) => {
      const map: Record<string, string> = {
        cal_search: "Buscar símbolo, empresa o sector...",
      };
      return map[key] ?? key;
    },
  }),
}));

describe("EarningsSearchBar", () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("renders with placeholder text from i18n", () => {
    render(<EarningsSearchBar value="" onChange={vi.fn()} />);
    expect(
      screen.getByPlaceholderText("Buscar símbolo, empresa o sector..."),
    ).toBeInTheDocument();
  });

  it("renders the search icon", () => {
    const { container } = render(
      <EarningsSearchBar value="" onChange={vi.fn()} />,
    );
    const svg = container.querySelector("svg");
    expect(svg).toBeInTheDocument();
  });

  it("does not show clear button when value is empty", () => {
    render(<EarningsSearchBar value="" onChange={vi.fn()} />);
    expect(screen.queryByLabelText("Clear search")).not.toBeInTheDocument();
  });

  it("shows clear button when text is present", () => {
    render(<EarningsSearchBar value="AAPL" onChange={vi.fn()} />);
    expect(screen.getByLabelText("Clear search")).toBeInTheDocument();
  });

  it("calls onChange with debounced value after 300ms", () => {
    const onChange = vi.fn();
    render(<EarningsSearchBar value="" onChange={onChange} />);

    const input = screen.getByPlaceholderText(
      "Buscar símbolo, empresa o sector...",
    );
    fireEvent.change(input, { target: { value: "NVDA" } });

    // Not called immediately
    expect(onChange).not.toHaveBeenCalled();

    // Called after 300ms
    act(() => {
      vi.advanceTimersByTime(300);
    });
    expect(onChange).toHaveBeenCalledWith("NVDA");
  });

  it("debounces rapid typing — only fires once after 300ms of inactivity", () => {
    const onChange = vi.fn();
    render(<EarningsSearchBar value="" onChange={onChange} />);

    const input = screen.getByPlaceholderText(
      "Buscar símbolo, empresa o sector...",
    );

    fireEvent.change(input, { target: { value: "A" } });
    act(() => {
      vi.advanceTimersByTime(100);
    });
    fireEvent.change(input, { target: { value: "AA" } });
    act(() => {
      vi.advanceTimersByTime(100);
    });
    fireEvent.change(input, { target: { value: "AAPL" } });

    // Still not called
    expect(onChange).not.toHaveBeenCalled();

    act(() => {
      vi.advanceTimersByTime(300);
    });
    expect(onChange).toHaveBeenCalledTimes(1);
    expect(onChange).toHaveBeenCalledWith("AAPL");
  });

  it("clears input and calls onChange immediately when clear button is clicked", () => {
    const onChange = vi.fn();
    render(<EarningsSearchBar value="TSLA" onChange={onChange} />);

    fireEvent.click(screen.getByLabelText("Clear search"));

    // onChange("") is called immediately from handleClear
    expect(onChange).toHaveBeenCalledWith("");
  });

  it("syncs local state when controlled value changes externally", () => {
    const onChange = vi.fn();
    const { rerender } = render(
      <EarningsSearchBar value="old" onChange={onChange} />,
    );

    const input = screen.getByPlaceholderText(
      "Buscar símbolo, empresa o sector...",
    ) as HTMLInputElement;
    expect(input.value).toBe("old");

    rerender(<EarningsSearchBar value="new" onChange={onChange} />);
    expect(input.value).toBe("new");
  });

  it("has accessible aria-label on the input", () => {
    render(<EarningsSearchBar value="" onChange={vi.fn()} />);
    expect(
      screen.getByLabelText("Buscar símbolo, empresa o sector..."),
    ).toBeInTheDocument();
  });
});
