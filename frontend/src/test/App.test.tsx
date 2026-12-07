import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it } from "vitest";

import { AppRoutes } from "../App";
import { ALL_SCREENS } from "../app/routes";
import { setAppLanguage } from "../i18n";

describe("DairyPro Phase 2 UI & Localization", () => {
  beforeEach(() => {
    window.localStorage.clear();
    setAppLanguage("gu");
  });

  it("renders dashboard in Gujarati by default with all 26 screens linked", () => {
    render(
      <MemoryRouter initialEntries={["/"]}>
        <AppRoutes />
      </MemoryRouter>,
    );

    expect(screen.getByText("નમસ્તે ખેડૂત મિત્ર")).toBeInTheDocument();
    expect(screen.getAllByText("DairyPro").length).toBeGreaterThan(0);
    expect(ALL_SCREENS).toHaveLength(26);
    expect(screen.getByText(/બધા મોડ્યુલો \(26 સ્ક્રીન\)/)).toBeInTheDocument();
  });

  it("switches languages live between Gujarati, Hindi, and English", () => {
    render(
      <MemoryRouter initialEntries={["/"]}>
        <AppRoutes />
      </MemoryRouter>,
    );

    fireEvent.click(screen.getByRole("button", { name: "हिन्दी" }));
    expect(screen.getByText("नमस्ते किसान मित्र")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "English" }));
    expect(screen.getByText("Welcome, Dairy Farmer")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "ગુજરાતી" }));
    expect(screen.getByText("નમસ્તે ખેડૂત મિત્ર")).toBeInTheDocument();
  });

  it("navigates to welcome and splash screens cleanly", () => {
    render(
      <MemoryRouter initialEntries={["/welcome"]}>
        <AppRoutes />
      </MemoryRouter>,
    );

    expect(
      screen.getByText("તમારા ડેરી ફાર્મનું સંપૂર્ણ ડિજિટલ સંચાલન"),
    ).toBeInTheDocument();
  });
});
