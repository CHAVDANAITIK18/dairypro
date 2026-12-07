export interface ScreenDefinition {
  id: number;
  key: string;
  path: string;
  titleKey: string;
  phase: number;
  group: "auth" | "core" | "operations" | "health" | "finance" | "services";
}

export const ALL_SCREENS: ScreenDefinition[] = [
  { id: 1, key: "splash", path: "/splash", titleKey: "screens.splash", phase: 2, group: "auth" },
  { id: 2, key: "welcome", path: "/welcome", titleKey: "screens.welcome", phase: 2, group: "auth" },
  { id: 3, key: "login", path: "/login", titleKey: "screens.login", phase: 4, group: "auth" },
  { id: 4, key: "register", path: "/register", titleKey: "screens.register", phase: 4, group: "auth" },
  { id: 5, key: "forgotPassword", path: "/forgot-password", titleKey: "screens.forgotPassword", phase: 4, group: "auth" },
  { id: 6, key: "dashboard", path: "/", titleKey: "screens.dashboard", phase: 2, group: "core" },
  { id: 7, key: "animals", path: "/animals", titleKey: "screens.animals", phase: 4, group: "core" },
  { id: 8, key: "addAnimal", path: "/animals/new", titleKey: "screens.addAnimal", phase: 4, group: "core" },
  { id: 9, key: "animalDetails", path: "/animals/sample", titleKey: "screens.animalDetails", phase: 4, group: "core" },
  { id: 10, key: "digitalIdCard", path: "/animals/sample/id-card", titleKey: "screens.digitalIdCard", phase: 8, group: "core" },
  { id: 11, key: "milkProduction", path: "/milk-production", titleKey: "screens.milkProduction", phase: 5, group: "operations" },
  { id: 12, key: "milkSales", path: "/milk-sales", titleKey: "screens.milkSales", phase: 5, group: "operations" },
  { id: 13, key: "customers", path: "/customers", titleKey: "screens.customers", phase: 5, group: "operations" },
  { id: 14, key: "payments", path: "/payments", titleKey: "screens.payments", phase: 5, group: "operations" },
  { id: 15, key: "pregnancies", path: "/pregnancies", titleKey: "screens.pregnancies", phase: 6, group: "health" },
  { id: 16, key: "breeding", path: "/breeding", titleKey: "screens.breeding", phase: 6, group: "health" },
  { id: 17, key: "vaccinations", path: "/vaccinations", titleKey: "screens.vaccinations", phase: 6, group: "health" },
  { id: 18, key: "health", path: "/health", titleKey: "screens.health", phase: 6, group: "health" },
  { id: 19, key: "feedExpenses", path: "/expenses/feed", titleKey: "screens.feedExpenses", phase: 7, group: "finance" },
  { id: 20, key: "otherExpenses", path: "/expenses/other", titleKey: "screens.otherExpenses", phase: 7, group: "finance" },
  { id: 21, key: "analytics", path: "/analytics", titleKey: "screens.analytics", phase: 7, group: "finance" },
  { id: 22, key: "veterinary", path: "/veterinary", titleKey: "screens.veterinary", phase: 9, group: "services" },
  { id: 23, key: "notifications", path: "/notifications", titleKey: "screens.notifications", phase: 9, group: "services" },
  { id: 24, key: "subscription", path: "/subscription", titleKey: "screens.subscription", phase: 10, group: "services" },
  { id: 25, key: "profile", path: "/profile", titleKey: "screens.profile", phase: 4, group: "services" },
  { id: 26, key: "settings", path: "/settings", titleKey: "screens.settings", phase: 2, group: "services" },
];
