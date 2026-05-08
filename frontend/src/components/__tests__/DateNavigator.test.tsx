import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { DateNavigator } from "../DateNavigator";

// Mock the LanguageContext
vi.mock("@/context/LanguageContext", () => ({
  useLanguage: () => ({
    language: "es" as const,
    setLanguage: vi.fn(),
    t: (key: string) => {
      const map: Record<string, string> = {
        cal_mon: "LUN", cal_tue: "MAR", cal_wed: "MIÉ", cal_thu: "JUE", cal_fri: "VIE",
        cal_jan: "ENE", cal_feb: "FEB", cal_mar: "MAR", cal_apr: "ABR",
        cal_may: "MAY", cal_jun: "JUN", cal_jul: "JUL", cal_aug: "AGO",
        cal_sep: "SEP", cal_oct: "OCT", cal_nov: "NOV", cal_dec: "DIC",
      };
      return map[key] ?? key;
    },
  }),
}));

describe("DateNavigator", () => {
  // Wednesday April 23, 2025
  const baseDate = new Date(2025, 3, 23);

  it("renders date range text for Semanal mode", () => {
    render(
      <DateNavigator baseDate={baseDate} viewMode="Semanal" onNavigate={vi.fn()} />,
    );
    // Week of Apr 21-25 → "21 ABR - 25 ABR"
    expect(screen.getByText("21 ABR - 25 ABR")).toBeInTheDocument();
  });

  it("renders date text for Diario mode", () => {
    render(
      <DateNavigator baseDate={baseDate} viewMode="Diario" onNavigate={vi.fn()} />,
    );
    // getWeekDays returns Mon of that week = Apr 21, so Diario shows "21 ABR"
    expect(screen.getByText("21 ABR")).toBeInTheDocument();
  });

  it("renders date text for Mensual mode", () => {
    render(
      <DateNavigator baseDate={baseDate} viewMode="Mensual" onNavigate={vi.fn()} />,
    );
    expect(screen.getByText("ABR 2025")).toBeInTheDocument();
  });

  it("renders date text for Trimestral mode", () => {
    render(
      <DateNavigator baseDate={baseDate} viewMode="Trimestral" onNavigate={vi.fn()} />,
    );
    // Apr → Jun 2025
    expect(screen.getByText("ABR 2025 - JUN 2025")).toBeInTheDocument();
  });

  it("navigates forward by 7 days in Semanal mode", () => {
    const onNavigate = vi.fn();
    render(
      <DateNavigator baseDate={baseDate} viewMode="Semanal" onNavigate={onNavigate} />,
    );
    fireEvent.click(screen.getByLabelText("Next"));
    expect(onNavigate).toHaveBeenCalledTimes(1);
    const newDate = onNavigate.mock.calls[0][0] as Date;
    expect(newDate.getDate()).toBe(30); // Apr 23 + 7 = Apr 30
  });

  it("navigates backward by 7 days in Semanal mode", () => {
    const onNavigate = vi.fn();
    render(
      <DateNavigator baseDate={baseDate} viewMode="Semanal" onNavigate={onNavigate} />,
    );
    fireEvent.click(screen.getByLabelText("Previous"));
    expect(onNavigate).toHaveBeenCalledTimes(1);
    const newDate = onNavigate.mock.calls[0][0] as Date;
    expect(newDate.getDate()).toBe(16); // Apr 23 - 7 = Apr 16
  });

  it("navigates by 1 day in Diario mode", () => {
    const onNavigate = vi.fn();
    render(
      <DateNavigator baseDate={baseDate} viewMode="Diario" onNavigate={onNavigate} />,
    );
    fireEvent.click(screen.getByLabelText("Next"));
    const newDate = onNavigate.mock.calls[0][0] as Date;
    expect(newDate.getDate()).toBe(24); // Apr 23 + 1
  });

  it("navigates by 1 month in Mensual mode", () => {
    const onNavigate = vi.fn();
    render(
      <DateNavigator baseDate={baseDate} viewMode="Mensual" onNavigate={onNavigate} />,
    );
    fireEvent.click(screen.getByLabelText("Next"));
    const newDate = onNavigate.mock.calls[0][0] as Date;
    expect(newDate.getMonth()).toBe(4); // May (0-indexed)
  });

  it("navigates by 3 months in Trimestral mode", () => {
    const onNavigate = vi.fn();
    render(
      <DateNavigator baseDate={baseDate} viewMode="Trimestral" onNavigate={onNavigate} />,
    );
    fireEvent.click(screen.getByLabelText("Next"));
    const newDate = onNavigate.mock.calls[0][0] as Date;
    expect(newDate.getMonth()).toBe(6); // July (0-indexed)
  });

  it("renders both navigation buttons", () => {
    render(
      <DateNavigator baseDate={baseDate} viewMode="Semanal" onNavigate={vi.fn()} />,
    );
    expect(screen.getByLabelText("Previous")).toBeInTheDocument();
    expect(screen.getByLabelText("Next")).toBeInTheDocument();
  });
});
