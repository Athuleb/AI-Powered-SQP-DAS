import { createNativeStackNavigator } from '@react-navigation/native-stack';

import { ROUTES } from '../constants/routes';
import AIAnalysisScreen from '../screens/AIAnalysis/AIAnalysisScreen';
import CorrectiveActionScreen from '../screens/CorrectiveActions/CorrectiveActionScreen';
import EightDScreen from '../screens/EightD/EightDScreen';
import FAIRScreen from '../screens/FAIR/FAIRScreen';
import NotificationsScreen from '../screens/Notifications/NotificationsScreen';
import QualityIssueDetailsScreen from '../screens/QualityIssues/QualityIssueDetailsScreen';
import QualityIssueFormScreen from '../screens/QualityIssues/QualityIssueFormScreen';
import ReportsScreen from '../screens/Reports/ReportsScreen';
import SCARScreen from '../screens/SCAR/SCARScreen';
import SettingsScreen from '../screens/Settings/SettingsScreen';
import SupplierDetailsScreen from '../screens/Suppliers/SupplierDetailsScreen';
import SupplierFormScreen from '../screens/Suppliers/SupplierFormScreen';
import UserFormScreen from '../screens/Users/UserFormScreen';
import UsersScreen from '../screens/Users/UsersScreen';
import { headerOptions } from './screenOptions';
import TabNavigator from './TabNavigator';

const Stack = createNativeStackNavigator();

// Tabs host the five primary areas; everything else is pushed on top so it
// gets a back button and the full screen height.
export default function MainNavigator() {
  return (
    <Stack.Navigator screenOptions={headerOptions}>
      <Stack.Screen name={ROUTES.TABS} component={TabNavigator} options={{ headerShown: false }} />
      <Stack.Screen
        name={ROUTES.SUPPLIER_DETAILS}
        component={SupplierDetailsScreen}
        options={{ title: 'Supplier Details' }}
      />
      <Stack.Screen
        name={ROUTES.SUPPLIER_FORM}
        component={SupplierFormScreen}
        options={({ route }) => ({
          title: route.params?.supplierId ? 'Edit Supplier' : 'New Supplier',
        })}
      />
      <Stack.Screen
        name={ROUTES.ISSUE_FORM}
        component={QualityIssueFormScreen}
        options={({ route }) => ({ title: route.params?.issueId ? 'Edit Issue' : 'New Issue' })}
      />
      <Stack.Screen name={ROUTES.USERS} component={UsersScreen} options={{ title: 'Users' }} />
      <Stack.Screen
        name={ROUTES.USER_FORM}
        component={UserFormScreen}
        options={({ route }) => ({ title: route.params?.userId ? 'Edit User' : 'New User' })}
      />
      <Stack.Screen
        name={ROUTES.ISSUE_DETAILS}
        component={QualityIssueDetailsScreen}
        options={{ title: 'Issue Details' }}
      />
      <Stack.Screen
        name={ROUTES.AI_ANALYSIS}
        component={AIAnalysisScreen}
        options={{ title: 'AI Analysis' }}
      />
      <Stack.Screen
        name={ROUTES.REPORTS}
        component={ReportsScreen}
        options={{ title: 'Reports' }}
      />
      <Stack.Screen name={ROUTES.SCAR} component={SCARScreen} options={{ title: 'SCAR' }} />
      <Stack.Screen
        name={ROUTES.EIGHT_D}
        component={EightDScreen}
        options={{ title: '8D Report' }}
      />
      <Stack.Screen name={ROUTES.FAIR} component={FAIRScreen} options={{ title: 'FAIR' }} />
      <Stack.Screen
        name={ROUTES.CORRECTIVE_ACTION}
        component={CorrectiveActionScreen}
        options={{ title: 'Corrective Action' }}
      />
      <Stack.Screen
        name={ROUTES.NOTIFICATIONS}
        component={NotificationsScreen}
        options={{ title: 'Notifications' }}
      />
      <Stack.Screen
        name={ROUTES.SETTINGS}
        component={SettingsScreen}
        options={{ title: 'Settings' }}
      />
    </Stack.Navigator>
  );
}
