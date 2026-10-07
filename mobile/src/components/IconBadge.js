import { MaterialCommunityIcons } from '@expo/vector-icons';
import { StyleSheet, View } from 'react-native';

import { tones } from '../constants/colors';
import { radius } from '../constants/layout';

/** Icon in a tinted rounded square. */
export default function IconBadge({ icon, tone = 'primary', size = 40, style }) {
  const palette = tones[tone] ?? tones.primary;
  return (
    <View style={[styles.box, { width: size, height: size, backgroundColor: palette.bg }, style]}>
      <MaterialCommunityIcons name={icon} size={size * 0.55} color={palette.fg} />
    </View>
  );
}

const styles = StyleSheet.create({
  box: { borderRadius: radius.md, alignItems: 'center', justifyContent: 'center' },
});
