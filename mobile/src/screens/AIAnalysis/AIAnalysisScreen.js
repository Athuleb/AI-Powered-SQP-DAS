import { MaterialCommunityIcons } from '@expo/vector-icons';
import { StyleSheet, View } from 'react-native';

import AppButton from '../../components/AppButton';
import AppCard from '../../components/AppCard';
import AppText from '../../components/AppText';
import LinkedIssueCard from '../../components/LinkedIssueCard';
import NoticeBanner from '../../components/NoticeBanner';
import ScreenContainer from '../../components/ScreenContainer';
import { colors } from '../../constants/colors';
import { PHASES } from '../../constants/config';
import { radius, spacing } from '../../constants/layout';
import { useLinkedIssue } from '../../hooks/useLinkedIssue';
import { showComingSoon } from '../../utils/comingSoon';

const CAPABILITIES = [
  'Quality defects',
  'Measurements',
  'Specifications',
  'Evidence',
  'Possible root causes',
  'Corrective actions',
];

export default function AIAnalysisScreen({ route }) {
  const linked = useLinkedIssue(route.params?.issueId);

  return (
    <ScreenContainer>
      <LinkedIssueCard linked={linked} />

      <AppCard style={styles.card}>
        <View style={styles.iconCircle}>
          <MaterialCommunityIcons name="robot-outline" size={40} color={colors.primary} />
        </View>
        <AppText variant="h2" style={styles.center}>
          AI Quality Analysis
        </AppText>
        <AppText variant="body" color={colors.textSecondary} style={styles.center}>
          No analysis available yet.
        </AppText>

        <AppText variant="body" style={styles.intro}>
          Upload a quality document and start AI analysis to identify:
        </AppText>
        <View style={styles.list}>
          {CAPABILITIES.map((item) => (
            <View key={item} style={styles.listItem}>
              <MaterialCommunityIcons name="check-circle" size={20} color={colors.success} />
              <AppText variant="body">{item}</AppText>
            </View>
          ))}
        </View>

        <AppButton
          title="Start AI Analysis"
          icon="play-circle-outline"
          onPress={() => showComingSoon('AI analysis', PHASES.AI_ANALYSIS)}
          style={styles.cta}
        />
      </AppCard>

      <NoticeBanner
        title="AI engine not connected"
        message={`Document processing and AI analysis are implemented in Phases ${PHASES.DOCUMENTS}–${PHASES.AI_ANALYSIS}. Nothing is analysed in Phase 1.`}
      />
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
  card: { marginBottom: spacing.lg },
  iconCircle: {
    alignSelf: 'center',
    width: 76,
    height: 76,
    borderRadius: radius.pill,
    backgroundColor: colors.primaryLight,
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: spacing.md,
  },
  center: { textAlign: 'center' },
  intro: { marginTop: spacing.xl },
  list: { marginTop: spacing.md, gap: spacing.sm },
  listItem: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  cta: { marginTop: spacing.xl },
});
