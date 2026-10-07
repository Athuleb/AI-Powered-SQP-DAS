import { MaterialCommunityIcons } from '@expo/vector-icons';
import { StyleSheet, View } from 'react-native';

import { tones } from '../constants/colors';
import { radius, spacing } from '../constants/layout';
import AppText from './AppText';

/** Inline informational message (e.g. "available in a later phase"). */
export default function NoticeBanner({
  message,
  title,
  icon = 'information-outline',
  tone = 'info',
  style,
}) {
  const palette = tones[tone] ?? tones.info;
  return (
    <View style={[styles.box, { backgroundColor: palette.bg }, style]}>
      <MaterialCommunityIcons name={icon} size={20} color={palette.fg} />
      <View style={styles.text}>
        {title ? (
          <AppText variant="bodyStrong" color={palette.fg}>
            {title}
          </AppText>
        ) : null}
        <AppText variant="body" color={palette.fg}>
          {message}
        </AppText>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  box: { flexDirection: 'row', gap: spacing.sm, padding: spacing.md, borderRadius: radius.md },
  text: { flex: 1, gap: 2 },
});
