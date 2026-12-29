import BackendStatus from '../components/BackendStatus';
import { colors } from '../constants/colors';

// Header shared by the main stack and the tab screens.
export const headerOptions = {
  headerStyle: { backgroundColor: colors.primary },
  headerTintColor: colors.textOnPrimary,
  headerTitleStyle: { fontWeight: '700', fontSize: 18 },
  headerShadowVisible: false,
  headerBackButtonDisplayMode: 'minimal',
  headerRight: () => <BackendStatus variant="header" light />,
  contentStyle: { backgroundColor: colors.background },
};
