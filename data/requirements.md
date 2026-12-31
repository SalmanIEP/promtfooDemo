# Demo Shop requirements

## Login
Users sign in with email and password. Password length must be between 8 and 64
characters inclusive. Invalid credentials display "Invalid email or password".
After 5 consecutive failed login attempts the account is locked for 15 minutes.
A successful login resets the consecutive failure counter to zero.

## Password reset
Users can request a password reset email. The reset link expires after 30 minutes.
A reset link can be used only once. The request response must not reveal whether
the email address is registered.

## Shopping cart
Each product quantity must be an integer between 1 and 10 inclusive.
Adding a quantity greater than 10 displays "Maximum quantity is 10".
Removing the last item leaves an empty cart with a total of zero.

## Shipping
Orders of 50 USD or more receive free standard shipping.
Orders below 50 USD have a standard shipping fee of 5 USD.
Only domestic delivery is supported.

## Returns
Unused products can be returned within 30 days of delivery.
Used products cannot be returned. Refunds go to the original payment method.
