import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";

import { ALL_SCREENS } from "./app/routes";
import { DashboardScreen } from "./screens/DashboardScreen";
import { ModuleScaffoldScreen, SettingsScreen } from "./screens/ModuleScreens";
import { SplashScreen } from "./screens/SplashScreen";
import { WelcomeScreen } from "./screens/WelcomeScreen";

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<DashboardScreen />} />
      <Route path="/splash" element={<SplashScreen />} />
      <Route path="/welcome" element={<WelcomeScreen />} />
      <Route path="/settings" element={<SettingsScreen />} />

      {ALL_SCREENS.filter(
        (s) => !["/", "/splash", "/welcome", "/settings"].includes(s.path),
      ).map((screen) => (
        <Route
          key={screen.key}
          path={screen.path}
          element={<ModuleScaffoldScreen titleKey={screen.titleKey} />}
        />
      ))}

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AppRoutes />
    </BrowserRouter>
  );
}
