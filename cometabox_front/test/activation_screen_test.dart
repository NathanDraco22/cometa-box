import 'package:cometabox_front/src/modules/activation/controllers/activation_view_controller.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('ActivationViewController validates OTP and manual URL modes', () {
    final controller = ActivationViewController(
      initialBaseUrl: 'https://api.cometabox.com/',
      initialNickname: ' Mi-Clinica ',
      initialApiKey: ' 123456 ',
      initialOriginServerUrl: 'https://sm.cometabox.com/',
    );

    expect(controller.useManualUrl, isFalse);
    expect(controller.obscureApiKey, isTrue);
    expect(controller.normalizedNickname, 'mi-clinica');
    expect(controller.normalizedApiKey, '123456');
    expect(controller.normalizedBaseUrl, 'https://api.cometabox.com');
    expect(controller.resolvedOriginServerUrl, 'https://sm.cometabox.com');

    expect(controller.validateApiKey(''), isNotNull);
    expect(controller.validateApiKey('123'), isNotNull);
    expect(controller.validateApiKey('123456'), isNull);

    controller.toggleObscureApiKey();
    expect(controller.obscureApiKey, isFalse);

    controller.setUseManualUrl(true);
    expect(controller.useManualUrl, isTrue);
    expect(controller.validateBaseUrl('not-a-url'), isNotNull);
    expect(controller.validateBaseUrl('https://api.cometabox.com'), isNull);

    controller.dispose();
  });
}
