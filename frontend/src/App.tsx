import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";

import { ALL_SCREENS } from "./app/routes";
import { AuthProvider } from "./context/AuthContext";
import {
  AddAnimalScreen,
  AnimalDetailsScreen,
  AnimalsListScreen,
} from "./screens/AnimalScreens";
import {
  ForgotPasswordScreen,
  LoginScreen,
  RegisterScreen,
} from "./screens/AuthScreens";
import { DashboardScreen } from "./screens/DashboardScreen";
import { DigitalIdCardScreen, PublicIdCardScreen } from "./screens/DigitalIdCardScreen";
import {
  FeedExpensesScreen,
  IncomeProfitScreen,
  OtherExpensesScreen,
} from "./screens/FinanceScreens";
import {
  BreedingScreen,
  HealthRecordsScreen,
  PregnanciesScreen,
  VaccinationsScreen,
} from "./screens/HealthBreedingScreens";
import { MilkProductionScreen } from "./screens/MilkProductionScreen";
import { ModuleScaffoldScreen, SettingsScreen } from "./screens/ModuleScreens";
import { ProfileScreen } from "./screens/ProfileScreen";
import { CustomersScreen, MilkSalesScreen, PaymentsScreen } from "./screens/SalesScreens";
import { NotificationsScreen, VeterinaryServicesScreen } from "./screens/ServiceScreens";
import { SplashScreen } from "./screens/SplashScreen";
import { SubscriptionScreen } from "./screens/SubscriptionScreen";
import { WelcomeScreen } from "./screens/WelcomeScreen";

const IMPLEMENTED_PATHS = new Set([
  "/",
  "/splash",
  "/welcome",
  "/login",
  "/register",
  "/forgot-password",
  "/profile",
  "/settings",
  "/animals",
  "/animals/new",
  "/animals/sample",
  "/animals/sample/id-card",
  "/milk-production",
  "/milk-sales",
  "/customers",
  "/payments",
  "/breeding",
  "/pregnancies",
  "/vaccinations",
  "/health",
  "/expenses/feed",
  "/expenses/other",
  "/analytics",
  "/veterinary",
  "/notifications",
  "/subscription",
]);

export function AppRoutes() {
  return (
    <AuthProvider>
      <Routes>
        <Route path="/" element={<DashboardScreen />} />
        <Route path="/splash" element={<SplashScreen />} />
        <Route path="/welcome" element={<WelcomeScreen />} />
        <Route path="/login" element={<LoginScreen />} />
        <Route path="/register" element={<RegisterScreen />} />
        <Route path="/forgot-password" element={<ForgotPasswordScreen />} />
        <Route path="/profile" element={<ProfileScreen />} />
        <Route path="/settings" element={<SettingsScreen />} />
        <Route path="/animals" element={<AnimalsListScreen />} />
        <Route path="/animals/new" element={<AddAnimalScreen />} />
        <Route path="/animals/:id" element={<AnimalDetailsScreen />} />
        <Route path="/milk-production" element={<MilkProductionScreen />} />
        <Route path="/customers" element={<CustomersScreen />} />
        <Route path="/milk-sales" element={<MilkSalesScreen />} />
        <Route path="/payments" element={<PaymentsScreen />} />
        <Route path="/breeding" element={<BreedingScreen />} />
        <Route path="/pregnancies" element={<PregnanciesScreen />} />
        <Route path="/vaccinations" element={<VaccinationsScreen />} />
        <Route path="/health" element={<HealthRecordsScreen />} />
        <Route path="/expenses/feed" element={<FeedExpensesScreen />} />
        <Route path="/expenses/other" element={<OtherExpensesScreen />} />
        <Route path="/analytics" element={<IncomeProfitScreen />} />
        <Route path="/veterinary" element={<VeterinaryServicesScreen />} />
        <Route path="/notifications" element={<NotificationsScreen />} />
        <Route path="/subscription" element={<SubscriptionScreen />} />

        {ALL_SCREENS.filter((s) => !IMPLEMENTED_PATHS.has(s.path)).map((screen) => (
          <Route
            key={screen.key}
            path={screen.path}
            element={<ModuleScaffoldScreen titleKey={screen.titleKey} />}
          />
        ))}
        <Route
          path="/animals/:id/id-card"
          element={<DigitalIdCardScreen />}
        />
        <Route path="/card/:qrToken" element={<PublicIdCardScreen />} />

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </AuthProvider>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AppRoutes />
    </BrowserRouter>
  );
}
