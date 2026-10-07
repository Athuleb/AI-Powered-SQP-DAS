import { MaterialCommunityIcons } from '@expo/vector-icons';
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';

import { colors } from '../constants/colors';
import { ROUTES } from '../constants/routes';
import DashboardScreen from '../screens/Dashboard/DashboardScreen';
import DocumentsScreen from '../screens/Documents/DocumentsScreen';
import ProfileScreen from '../screens/Profile/ProfileScreen';
import QualityIssuesScreen from '../screens/QualityIssues/QualityIssuesScreen';
import SuppliersScreen from '../screens/Suppliers/SuppliersScreen';
import { headerOptions } from './screenOptions';

const Tab = createBottomTabNavigator();

const TABS = {
  [ROUTES.HOME]: { label: 'Home', icon: 'view-dashboard', iconOutline: 'view-dashboard-outline' },
  [ROUTES.ISSUES]: {
    label: 'Issues',
    icon: 'clipboard-alert',
    iconOutline: 'clipboard-alert-outline',
  },
  [ROUTES.SUPPLIERS]: { label: 'Suppliers', icon: 'factory', iconOutline: 'factory' },
  [ROUTES.DOCUMENTS]: {
    label: 'Documents',
    icon: 'file-document-multiple',
    iconOutline: 'file-document-multiple-outline',
  },
  [ROUTES.PROFILE]: {
    label: 'Profile',
    icon: 'account-circle',
    iconOutline: 'account-circle-outline',
  },
};

export default function TabNavigator() {
  return (
    <Tab.Navigator
      initialRouteName={ROUTES.HOME}
      screenOptions={({ route }) => {
        const tab = TABS[route.name];
        return {
          ...headerOptions,
          tabBarLabel: tab.label,
          tabBarActiveTintColor: colors.primary,
          tabBarInactiveTintColor: colors.textMuted,
          tabBarLabelStyle: { fontSize: 11, fontWeight: '600' },
          tabBarStyle: { backgroundColor: colors.surface, borderTopColor: colors.border },
          tabBarIcon: ({ focused, color, size }) => (
            <MaterialCommunityIcons
              name={focused ? tab.icon : tab.iconOutline}
              size={size}
              color={color}
            />
          ),
        };
      }}
    >
      <Tab.Screen name={ROUTES.HOME} component={DashboardScreen} options={{ headerShown: false }} />
      <Tab.Screen
        name={ROUTES.ISSUES}
        component={QualityIssuesScreen}
        options={{ title: 'Quality Issues' }}
      />
      <Tab.Screen
        name={ROUTES.SUPPLIERS}
        component={SuppliersScreen}
        options={{ title: 'Suppliers' }}
      />
      <Tab.Screen
        name={ROUTES.DOCUMENTS}
        component={DocumentsScreen}
        options={{ title: 'Documents' }}
      />
      <Tab.Screen name={ROUTES.PROFILE} component={ProfileScreen} options={{ title: 'Profile' }} />
    </Tab.Navigator>
  );
}
