import { Platform } from 'react-native';

export const spacing = { xs: 4, sm: 8, md: 12, lg: 16, xl: 24, xxl: 32 };

export const radius = { sm: 6, md: 10, lg: 14, pill: 999 };

export const sizes = {
  touchTarget: 48,
  inputHeight: 50,
  buttonHeight: 50,
  maxContentWidth: 640,
};

export const shadow = Platform.select({
  ios: {
    shadowColor: '#0B1F36',
    shadowOpacity: 0.08,
    shadowRadius: 8,
    shadowOffset: { width: 0, height: 2 },
  },
  default: { elevation: 2 },
});
