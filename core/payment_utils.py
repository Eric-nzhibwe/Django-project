"""
Payment Gateway Utilities for ZamTravel
Supports: Stripe, Flutterwave, Mobile Money
"""
import os
import json
import requests
from decimal import Decimal
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


class PaymentGateway:
    """Base payment gateway class"""
    
    def __init__(self):
        self.test_mode = getattr(settings, 'PAYMENT_TEST_MODE', True)
    
    def process_payment(self, amount, currency, payment_method, customer_data):
        """Process payment - to be implemented by subclasses"""
        raise NotImplementedError


class StripePaymentGateway(PaymentGateway):
    """Stripe payment gateway for card payments"""
    
    def __init__(self):
        super().__init__()
        self.api_key = getattr(settings, 'STRIPE_SECRET_KEY', 'sk_test_...')
        self.publishable_key = getattr(settings, 'STRIPE_PUBLISHABLE_KEY', 'pk_test_...')
    
    def process_payment(self, amount, currency, payment_method, customer_data):
        """Process Stripe payment"""
        try:
            import stripe
            stripe.api_key = self.api_key
            
            # Create payment intent
            intent = stripe.PaymentIntent.create(
                amount=int(amount * 100),  # Convert to cents
                currency=currency.lower(),
                payment_method=payment_method,
                confirm=True,
                description=f"ZamTravel Booking - {customer_data.get('booking_id')}",
                metadata={
                    'booking_id': customer_data.get('booking_id'),
                    'customer_email': customer_data.get('email'),
                    'customer_name': customer_data.get('name')
                }
            )
            
            return {
                'success': True,
                'transaction_id': intent.id,
                'status': intent.status,
                'amount': amount,
                'currency': currency,
                'payment_method': 'card'
            }
        except Exception as e:
            logger.error(f"Stripe payment error: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }


class FlutterwavePaymentGateway(PaymentGateway):
    """Flutterwave payment gateway for African payments"""
    
    def __init__(self):
        super().__init__()
        self.secret_key = getattr(settings, 'FLUTTERWAVE_SECRET_KEY', 'FLWSECK_TEST-...')
        self.public_key = getattr(settings, 'FLUTTERWAVE_PUBLIC_KEY', 'FLWPUBK_TEST-...')
        self.base_url = 'https://api.flutterwave.com/v3'
    
    def process_payment(self, amount, currency, payment_method, customer_data):
        """Process Flutterwave payment"""
        try:
            headers = {
                'Authorization': f'Bearer {self.secret_key}',
                'Content-Type': 'application/json'
            }
            
            payload = {
                'tx_ref': customer_data.get('booking_id'),
                'amount': str(amount),
                'currency': currency,
                'payment_type': payment_method,
                'redirect_url': customer_data.get('redirect_url'),
                'customer': {
                    'email': customer_data.get('email'),
                    'name': customer_data.get('name'),
                    'phonenumber': customer_data.get('phone', '')
                },
                'customizations': {
                    'title': 'ZamTravel Booking',
                    'description': f"Booking #{customer_data.get('booking_id')}",
                    'logo': 'https://zamtravel.com/static/logo/Zam.png'
                }
            }
            
            response = requests.post(
                f'{self.base_url}/payments',
                headers=headers,
                json=payload
            )
            
            result = response.json()
            
            if result.get('status') == 'success':
                return {
                    'success': True,
                    'transaction_id': result['data']['id'],
                    'payment_link': result['data']['link'],
                    'status': 'pending',
                    'amount': amount,
                    'currency': currency
                }
            else:
                return {
                    'success': False,
                    'error': result.get('message', 'Payment failed')
                }
        except Exception as e:
            logger.error(f"Flutterwave payment error: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }


class MobileMoneyGateway(PaymentGateway):
    """Mobile Money payment gateway for Zambian providers"""
    
    PROVIDERS = {
        'mtn': 'MTN Mobile Money',
        'airtel': 'Airtel Money',
        'zamtel': 'Zamtel Kwacha'
    }
    
    def __init__(self):
        super().__init__()
        self.api_key = getattr(settings, 'MOBILE_MONEY_API_KEY', 'test_key')
    
    def process_payment(self, amount, currency, payment_method, customer_data):
        """Process Mobile Money payment"""
        try:
            provider = customer_data.get('provider', 'mtn')
            phone = customer_data.get('phone')
            
            # In test mode, simulate successful payment
            if self.test_mode:
                return {
                    'success': True,
                    'transaction_id': f'MM{customer_data.get("booking_id")}',
                    'status': 'success',
                    'amount': amount,
                    'currency': currency,
                    'payment_method': f'mobile_money_{provider}',
                    'provider': self.PROVIDERS.get(provider, provider),
                    'phone': phone
                }
            
            # Production: Integrate with actual Mobile Money API
            # This would vary by provider (MTN, Airtel, Zamtel)
            # Example structure:
            payload = {
                'amount': str(amount),
                'currency': currency,
                'phone': phone,
                'reference': customer_data.get('booking_id'),
                'description': 'ZamTravel Booking'
            }
            
            # Make API call to provider
            # response = requests.post(provider_api_url, json=payload, headers=headers)
            
            return {
                'success': True,
                'transaction_id': f'MM{customer_data.get("booking_id")}',
                'status': 'pending',
                'amount': amount,
                'currency': currency,
                'payment_method': f'mobile_money_{provider}'
            }
        except Exception as e:
            logger.error(f"Mobile Money payment error: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }


class BankTransferGateway(PaymentGateway):
    """Bank Transfer payment gateway"""
    
    BANKS = {
        'zanaco': 'Zanaco',
        'fnb': 'First National Bank',
        'stanbic': 'Stanbic Bank',
        'standard_chartered': 'Standard Chartered'
    }
    
    def process_payment(self, amount, currency, payment_method, customer_data):
        """Generate bank transfer reference"""
        try:
            bank = customer_data.get('bank', 'zanaco')
            reference = f"ZT{customer_data.get('booking_id')}"
            
            return {
                'success': True,
                'transaction_id': reference,
                'status': 'pending',
                'amount': amount,
                'currency': currency,
                'payment_method': 'bank_transfer',
                'bank': self.BANKS.get(bank, bank),
                'reference': reference,
                'instructions': self._get_bank_instructions(bank, reference, amount)
            }
        except Exception as e:
            logger.error(f"Bank transfer error: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _get_bank_instructions(self, bank, reference, amount):
        """Get bank transfer instructions"""
        return {
            'account_name': 'ZamTravel Ltd',
            'account_number': '1234567890',
            'bank': self.BANKS.get(bank, bank),
            'branch': 'Lusaka Main Branch',
            'swift_code': 'ZAMTZMLX',
            'reference': reference,
            'amount': amount,
            'note': f'Please use reference: {reference} when making payment'
        }


class PaymentProcessor:
    """Main payment processor that routes to appropriate gateway"""
    
    def __init__(self):
        self.gateways = {
            'card': StripePaymentGateway(),
            'flutterwave': FlutterwavePaymentGateway(),
            'mobile_money': MobileMoneyGateway(),
            'bank_transfer': BankTransferGateway()
        }
    
    def process(self, payment_data):
        """Process payment through appropriate gateway"""
        payment_method = payment_data.get('payment_method', 'card')
        
        # Route to appropriate gateway
        if payment_method in ['mtn', 'airtel', 'zamtel']:
            gateway = self.gateways['mobile_money']
            payment_data['provider'] = payment_method
            payment_method = 'mobile_money'
        elif payment_method in ['zanaco', 'fnb', 'stanbic', 'standard_chartered']:
            gateway = self.gateways['bank_transfer']
            payment_data['bank'] = payment_method
            payment_method = 'bank_transfer'
        else:
            gateway = self.gateways.get(payment_method, self.gateways['card'])
        
        # Process payment
        result = gateway.process_payment(
            amount=Decimal(str(payment_data.get('amount', 0))),
            currency=payment_data.get('currency', 'ZMW'),
            payment_method=payment_method,
            customer_data=payment_data
        )
        
        return result
    
    def verify_payment(self, transaction_id, payment_method):
        """Verify payment status"""
        # Implement verification logic based on payment method
        # This would query the payment gateway to confirm status
        return {
            'verified': True,
            'status': 'success',
            'transaction_id': transaction_id
        }


def get_payment_processor():
    """Get payment processor instance"""
    return PaymentProcessor()
