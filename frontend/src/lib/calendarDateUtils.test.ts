import { describe, it, expect } from "vitest";
import { getWeekDays, formatDayLabel, getDateRangeText } from "./calendarDateUtils";

/** Stub translation function that returns the key uppercased (simulates Spanish) */
const mockT = ((key: string) => {
  const map: Record<string, string> = {
    cal_mon: "LUN", cal_tue: "MAR", cal_wed: "MIÉ", cal_thu: "JUE", cal_fri: "VIE",
    cal_jan: "ENE", cal_feb: "FEB", cal_mar: "MAR", cal_apr: "ABR",
    cal_may: "MAY", cal_jun: "JUN", cal_jul: "JUL", cal_aug: "AGO",
    cal_sep: "SEP", cal_oct: "OCT", cal_nov: "NOV", cal_dec: "DIC",
  };
  return map[key] ?? key;
// eslint-disable-next-line @typescript-eslint/no-explicit-any
}) as any;

describe("getWeekDays", () => {
  it("returns 5 days (Mon-Fri) for a mid-week date", () => {
    // Wednesday April 23, 2025
    const days = getWeekDays(new Date(2025, 3, 23));
    expect(days).toHaveLength(5);
    expect(days[0].getDay()).toBe(1); // Monday
    expect(days[4].getDay()).toBe(5); // Friday
    expect(days[0].getDate()).toBe(21);
    expect(days[4].getDate()).toBe(25);
  });

  it("returns correct week when given a Monday", () => {
    const days = getWeekDays(new Date(2025, 3, 21));
    expect(days[0].getDate()).toBe(21);
    expect(days[4].getDate()).toBe(25);
  });

  it("returns correct week when given a Sunday", () => {
    // Sunday April 27, 2025 → should give Mon Apr 21 – Fri Apr 25
    const days = getWeekDays(new Date(2025, 3, 27));
    expect(days[0].getDate()).toBe(21);
    expect(days[0].getMonth()).toBe(3); // April
  });

  it("handles month boundary correctly", () => {
    // Friday May 2, 2025 → Mon Apr 28 – Fri May 2
    const days = getWeekDays(new Date(2025, 4, 2));
    expect(days[0].getDate()).toBe(28);
    expect(days[0].getMonth()).toBe(3); // April
    expect(days[4].getDate()).toBe(2);
    expect(days[4].getMonth()).toBe(4); // May
  });
});

describe("formatDayLabel", () => {
  it("formats a Monday correctly", () => {
    const label = formatDayLabel(new Date(2025, 3, 21), mockT);
    expect(label).toBe("LUN 21 ABR");
  });

  it("formats a Friday correctly", () => {
    const label = formatDayLabel(new Date(2025, 3, 25), mockT);
    expect(label).toBe("VIE 25 ABR");
  });

  it("formats a date in January", () => {
    const label = formatDayLabel(new Date(2025, 0, 6), mockT);
    expect(label).toBe("LUN 6 ENE");
  });
});

describe("getDateRangeText", () => {
  const weekDays = getWeekDays(new Date(2025, 3, 23));

  it("returns week range for Semanal mode", () => {
    const text = getDateRangeText(weekDays, "Semanal", mockT);
    expect(text).toBe("21 ABR - 25 ABR");
  });

  it("returns single day for Diario mode", () => {
    const text = getDateRangeText(weekDays, "Diario", mockT);
    expect(text).toBe("21 ABR");
  });

  it("returns month + year for Mensual mode", () => {
    const text = getDateRangeText(weekDays, "Mensual", mockT);
    expect(text).toBe("ABR 2025");
  });

  it("returns quarter range for Trimestral mode", () => {
    const text = getDateRangeText(weekDays, "Trimestral", mockT);
    expect(text).toBe("ABR 2025 - JUN 2025");
  });

  it("handles cross-month week range", () => {
    // Mon Apr 28 – Fri May 2
    const crossMonthDays = getWeekDays(new Date(2025, 4, 1));
    const text = getDateRangeText(crossMonthDays, "Semanal", mockT);
    expect(text).toBe("28 ABR - 2 MAY");
  });

  it("returns empty string for empty days array", () => {
    expect(getDateRangeText([], "Semanal", mockT)).toBe("");
  });
});
