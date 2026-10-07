import { Text } from 'react-native';

import { colors } from '../constants/colors';
import { MAX_FONT_SCALE, typography } from '../constants/typography';

/** Themed text. `variant` selects a typography style, `color` a colour token. */
export default function AppText({
  variant = 'body',
  color = colors.textPrimary,
  style,
  children,
  ...rest
}) {
  return (
    <Text
      maxFontSizeMultiplier={MAX_FONT_SCALE}
      style={[typography[variant], { color }, style]}
      {...rest}
    >
      {children}
    </Text>
  );
}
