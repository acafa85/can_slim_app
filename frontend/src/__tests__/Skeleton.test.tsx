import { describe, it, expect } from "vitest";
import { render } from "@testing-library/react";
import React from "react";
import { Skeleton } from "@/components/Skeleton";

describe("Skeleton", () => {
  it("renders default text variant", () => {
    const { container } = render(<Skeleton />);
    const el = container.firstChild as HTMLElement;
    expect(el).toBeInTheDocument();
    expect(el.style.height).toBe("16px");
    expect(el.style.width).toBe("100%");
    expect(el.className).toContain("rounded-md");
  });

  it("renders rect variant with default sizes", () => {
    const { container } = render(<Skeleton variant="rect" />);
    const el = container.firstChild as HTMLElement;
    expect(el.style.height).toBe("120px");
    expect(el.style.width).toBe("100%");
    expect(el.className).toContain("rounded-2xl");
  });

  it("renders circle variant with equal width and height", () => {
    const { container } = render(<Skeleton variant="circle" />);
    const el = container.firstChild as HTMLElement;
    expect(el.style.width).toBe("40px");
    expect(el.style.height).toBe("40px");
    expect(el.className).toContain("rounded-full");
  });

  it("circle uses width prop as diameter for both dimensions", () => {
    const { container } = render(<Skeleton variant="circle" width="60px" />);
    const el = container.firstChild as HTMLElement;
    expect(el.style.width).toBe("60px");
    expect(el.style.height).toBe("60px");
  });

  it("renders chart variant with default 200px height", () => {
    const { container } = render(<Skeleton variant="chart" />);
    const el = container.firstChild as HTMLElement;
    expect(el.style.height).toBe("200px");
    expect(el.className).toContain("rounded-2xl");
  });

  it("renders table-row variant with default 5 rows", () => {
    const { container } = render(<Skeleton variant="table-row" />);
    const wrapper = container.firstChild as HTMLElement;
    expect(wrapper.children.length).toBe(5);
  });

  it("renders table-row variant with custom rows count", () => {
    const { container } = render(<Skeleton variant="table-row" rows={3} />);
    const wrapper = container.firstChild as HTMLElement;
    expect(wrapper.children.length).toBe(3);
  });

  it("table-row rows each have shimmer animation", () => {
    const { container } = render(<Skeleton variant="table-row" rows={2} />);
    const wrapper = container.firstChild as HTMLElement;
    const row = wrapper.children[0] as HTMLElement;
    expect(row.style.animation).toContain("shimmer");
  });

  it("card variant is backward compatible (maps to rect)", () => {
    const { container } = render(<Skeleton variant="card" height="100px" />);
    const el = container.firstChild as HTMLElement;
    expect(el.style.height).toBe("100px");
    expect(el.className).toContain("rounded-2xl");
  });

  it("applies custom width and height", () => {
    const { container } = render(<Skeleton variant="rect" width="200px" height="50px" />);
    const el = container.firstChild as HTMLElement;
    expect(el.style.width).toBe("200px");
    expect(el.style.height).toBe("50px");
  });

  it("applies custom className", () => {
    const { container } = render(<Skeleton className="my-custom-class" />);
    const el = container.firstChild as HTMLElement;
    expect(el.className).toContain("my-custom-class");
  });

  it("all non-table-row variants have shimmer animation", () => {
    const variants = ["text", "rect", "circle", "chart"] as const;
    for (const variant of variants) {
      const { container } = render(<Skeleton variant={variant} />);
      const el = container.firstChild as HTMLElement;
      expect(el.style.animation).toContain("shimmer");
    }
  });
});
