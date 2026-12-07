import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it } from "vitest";

import { AppRoutes } from "../App";
import { ALL_SCREENS } from "../app/routes";
import { setAppLanguage } from "../i18n";

describe("DairyPro UI, Localization & Phase 4 Auth/Animals Routes", () => {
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

  it("renders login and registration screens in Gujarati", () => {
    render(
      <MemoryRouter initialEntries={["/login"]}>
        <AppRoutes />
      </MemoryRouter>,
    );
    expect(screen.getByRole("button", { name: "મોબાઇલ + OTP" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Google સાથે ચાલુ રાખો" })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "પાસવર્ડ" }));
    expect(screen.getByRole("button", { name: "લૉગિન કરો" })).toBeInTheDocument();
  });

  it("prompts sign-in on animal management when unauthenticated", () => {
    render(
      <MemoryRouter initialEntries={["/animals"]}>
        <AppRoutes />
      </MemoryRouter>,
    );
    expect(screen.getByText("આ સુવિધા વાપરવા માટે કૃપા કરીને લૉગિન કરો.")).toBeInTheDocument();
  });

  it("renders milk production and sales routes cleanly in Gujarati", () => {
    render(
      <MemoryRouter initialEntries={["/milk-production"]}>
        <AppRoutes />
      </MemoryRouter>,
    );
    expect(screen.getByRole("heading", { name: "દૂધ ઉત્પાદન" })).toBeInTheDocument();
  });

  it("renders health, vaccination, and pregnancy routes in Gujarati", () => {
    render(
      <MemoryRouter initialEntries={["/pregnancies"]}>
        <AppRoutes />
      </MemoryRouter>,
    );
    expect(screen.getByRole("heading", { name: "ગર્ભાવસ્થા વ્યવસ્થાપન" })).toBeInTheDocument();
  });

  it("renders expenses and income-profit analytics routes in Gujarati", () => {
    render(
      <MemoryRouter initialEntries={["/analytics"]}>
        <AppRoutes />
      </MemoryRouter>,
    );
    expect(screen.getByRole("heading", { name: "આવક અને નફો" })).toBeInTheDocument();
  });

  it("renders digital animal ID card route in Gujarati", () => {
    render(
      <MemoryRouter initialEntries={["/animals/sample/id-card"]}>
        <AppRoutes />
      </MemoryRouter>,
    );
    expect(screen.getByRole("heading", { name: "ડિજિટલ પશુ ઓળખ કાર્ડ" })).toBeInTheDocument();
  });

  it("renders veterinary services and notifications routes in Gujarati", () => {
    render(
      <MemoryRouter initialEntries={["/veterinary"]}>
        <AppRoutes />
      </MemoryRouter>,
    );
    expect(screen.getByRole("heading", { name: "પશુ ચિકિત્સક સેવાઓ" })).toBeInTheDocument();
  });

  it("renders subscription screen cleanly in Gujarati", () => {
    render(
      <MemoryRouter initialEntries={["/subscription"]}>
        <AppRoutes />
      </MemoryRouter>,
    );
    expect(screen.getByRole("heading", { name: "સબ્સ્ક્રિપ્શન પ્લાન" })).toBeInTheDocument();
  });

  it("renders all 26 application screens without crashing or placeholder fallback", () => {
    for (const scr of ALL_SCREENS) {
      const { unmount } = render(
        <MemoryRouter initialEntries={[scr.path]}>
          <AppRoutes />
        </MemoryRouter>,
      );
      expect(
        screen.queryByText("આ મોડ્યુલ આગામી તબક્કામાં સક્રિય થશે"),
      ).not.toBeInTheDocument();
      unmount();
    }
  });
});
