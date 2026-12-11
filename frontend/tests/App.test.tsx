import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, it, expect } from "vitest";
import App from "../src/App";
import { AboutPage } from "../src/pages/public/AboutPage";
import { AuthProvider } from "../src/state/AuthContext";

describe("ZRXPLAY App", () => {
  it("renders ZRXPLAY landing page with MTRX TECH branding and tagline", () => {
    render(<App />);
    expect(screen.getAllByText(/ZRXPLAY/i).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/HOST\. PLAY\. COMPETE\./i).length).toBeGreaterThan(0);
    expect(screen.getByText(/Luck & Speed/i)).toBeInTheDocument();
    expect(screen.getByText(/Sabotage/i)).toBeInTheDocument();
    expect(screen.getByText(/Strategy \/ Defense/i)).toBeInTheDocument();
    expect(screen.getByText(/Economy \/ Idle/i)).toBeInTheDocument();
  });

  it("renders AboutPage with logo and MARAPATHRAN V attribution", () => {
    render(
      <AuthProvider>
        <MemoryRouter>
          <AboutPage />
        </MemoryRouter>
      </AuthProvider>
    );
    expect(screen.getByText(/About ZRXPLAY/i)).toBeInTheDocument();
    expect(
      screen.getByText(/developed by MARAPATHRAN V \(founder of MTRX TECH\)/i)
    ).toBeInTheDocument();
  });
});
