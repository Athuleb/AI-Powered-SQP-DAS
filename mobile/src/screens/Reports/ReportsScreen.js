import { MaterialCommunityIcons } from '@expo/vector-icons';
import { StyleSheet, View } from 'react-native';

import AppCard from '../../components/AppCard';
import AppText from '../../components/AppText';
import IconBadge from '../../components/IconBadge';
import NoticeBanner from '../../components/NoticeBanner';
import ScreenContainer from '../../components/ScreenContainer';
import { colors } from '../../constants/colors';
import { PHASES } from '../../constants/config';
import { spacing } from '../../constants/layout';
import { ROUTES } from '../../constants/routes';

const REPORT_TYPES = [
  {
    route: ROUTES.SCAR,
    title: 'SCAR',
    description: 'Supplier Corrective Action Request',
    icon: 'file-document-edit-outline',
    tone: 'primary',
  },
  {
    route: ROUTES.EIGHT_D,
    title: '8D Report',
    description: 'Eight-discipline problem-solving report',
    icon: 'format-list-numbered',
    tone: 'info',
  },
  {
    route: ROUTES.FAIR,
    title: 'FAIR',
    description: 'First Article Inspection Report',
    icon: 'ruler-square',
    tone: 'success',
  },
  {
    route: ROUTES.CORRECTIVE_ACTION,
    title: 'Corrective Action',
    description: 'Track actions and their effectiveness',
    icon: 'wrench-outline',
    tone: 'orange',
  },
];

export default function ReportsScreen({ navigation }) {
  return (
    <ScreenContainer>
      <NoticeBanner
        message={`Report generation arrives in Phase ${PHASES.REPORT_GENERATION}. Open a report type to preview its layout.`}
        style={styles.notice}
      />
      <View style={styles.list}>
        {REPORT_TYPES.map((report) => (
          <AppCard
            key={report.route}
            onPress={() => navigation.navigate(report.route)}
            accessibilityLabel={`Open ${report.title}`}
          >
            <View style={styles.row}>
              <IconBadge icon={report.icon} tone={report.tone} size={44} />
              <View style={styles.text}>
                <AppText variant="h3">{report.title}</AppText>
                <AppText variant="caption" color={colors.textSecondary}>
                  {report.description}
                </AppText>
              </View>
              <MaterialCommunityIcons name="chevron-right" size={22} color={colors.textMuted} />
            </View>
          </AppCard>
        ))}
      </View>
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
  notice: { marginBottom: spacing.lg },
  list: { gap: spacing.md },
  row: { flexDirection: 'row', alignItems: 'center', gap: spacing.md },
  text: { flex: 1 },
});
