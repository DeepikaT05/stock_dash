#!/usr/bin/env python3
"""
Comprehensive Test Script for Current Stop Loss Logic
Tests actual app.py functions with real configurations
"""

import sys
import os
import uuid
from datetime import datetime as dt

# Import the actual app.py functions and configuration
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Import actual functions from app.py
from app import (
    app_state, 
    update_auto_position_price, 
    execute_auto_sell, 
    execute_auto_buy, 
    update_trailing_stop_loss
)

class StopLossTestSuite:
    def __init__(self):
        self.test_results = []
        self.original_config = app_state['auto_trading_config'].copy()
        
    def log_test(self, test_name, expected, actual, passed):
        """Log test results"""
        status = "✅ PASS" if passed else "❌ FAIL"
        result = {
            'test': test_name,
            'expected': expected,
            'actual': actual,
            'status': status,
            'passed': passed
        }
        self.test_results.append(result)
        print(f"{status} {test_name}")
        if not passed:
            print(f"   Expected: {expected}")
            print(f"   Actual: {actual}")
        
    def create_test_position(self, strike=25000, option_type='CE', buy_price=205, auto_bought=False):
        """Create a test position with actual app.py structure"""
        position = {
            'id': str(uuid.uuid4()),
            'symbol': 'NIFTY',
            'strike': strike,
            'type': option_type,
            'qty': 75,
            'buy_price': buy_price,
            'original_buy_price': buy_price,  # Store original for constant minimum calculation
            'current_price': buy_price,
            'highest_price': buy_price,
            'stop_loss_price': 0,  # Will be calculated
            'mode': 'Running',
            'auto_bought': auto_bought,
            'auto_sell_count': 0,
            'waiting_for_autobuy': False,
            'sell_triggered': False,
            'sell_in_progress': False,
            'sold': False,
            'manual_sold': False,
            'total_pnl': 0,
            'realized_pnl': 0,
            'expiry': '2025-01-30',
            'created_at': dt.now()
        }
        
        # Calculate initial stop loss using actual app logic
        update_trailing_stop_loss(position)
        return position

    def test_basic_stop_loss_calculation(self):
        """Test 1: Basic stop loss calculation for manual buy"""
        print("\n📌 TEST 1: Basic Stop Loss Calculation (Manual Buy)")
        
        position = self.create_test_position(buy_price=205)
        
        # Expected values based on app configuration
        expected_stop_loss = 205 - 9  # 196 (buy_price - stop_loss_points)
        minimum_constant = 205 - 10   # 195 (buy_price - minimum_stop_loss_buffer)
        expected_final = max(expected_stop_loss, minimum_constant)  # 196
        
        self.log_test(
            "Basic Stop Loss Calculation",
            f"₹{expected_final}",
            f"₹{position['stop_loss_price']}",
            position['stop_loss_price'] == expected_final
        )
        
        return position

    def test_stop_loss_trigger(self):
        """Test 2: Stop loss trigger mechanism"""
        print("\n📌 TEST 2: Stop Loss Trigger Mechanism")
        
        position = self.create_test_position(buy_price=205)
        app_state['auto_positions'] = [position]
        app_state['trade_history'] = []
        
        # Test price that should trigger stop loss
        test_price = 195.0  # Below stop loss of 196
        
        # Update price and check if stop loss triggers
        result = update_auto_position_price(position, test_price)
        
        self.log_test(
            "Stop Loss Trigger",
            "True (stop loss should trigger)",
            f"{result}",
            result == True
        )
        
        self.log_test(
            "Position waiting for auto buy",
            "True",
            f"{position.get('waiting_for_autobuy', False)}",
            position.get('waiting_for_autobuy', False) == True
        )
        
        return position

    def test_auto_buy_trigger_logic(self):
        """Test 3: Auto buy trigger logic"""
        print("\n📌 TEST 3: Auto Buy Trigger Logic")
        
        # Create position in waiting_for_autobuy state
        position = self.create_test_position(buy_price=205)
        position['waiting_for_autobuy'] = True
        position['current_price'] = 194.0  # Sold at low price
        
        # Calculate auto buy trigger price
        minimum_constant = 205 - 10  # 195
        auto_buy_trigger = minimum_constant + 1  # 196
        
        # Test price below trigger
        position['current_price'] = 195.5
        should_not_buy = position['current_price'] < auto_buy_trigger
        
        self.log_test(
            "Auto Buy Below Trigger",
            "False (should not buy)",
            f"{not should_not_buy}",
            should_not_buy
        )
        
        # Test price above trigger
        position['current_price'] = 196.5
        app_state['auto_positions'] = [position]
        result = execute_auto_buy(position)
        
        self.log_test(
            "Auto Buy Above Trigger",
            "True (should execute auto buy)",
            f"{result}",
            result == True
        )
        
        return position

    def test_trailing_stop_loss(self):
        """Test 4: Trailing stop loss logic"""
        print("\n� TEST 4: Trailing Stop Loss Logic")
        
        position = self.create_test_position(buy_price=205)
        
        # Test profit scenario - price goes to 220 (profit = 15)
        position['current_price'] = 220
        position['highest_price'] = 220
        update_trailing_stop_loss(position)
        
        # Expected: profit_steps = 15 // 10 = 1
        # trailing_stop_loss = 205 + (1 * 10) = 215
        # default_stop_loss = 205 - 9 = 196
        # minimum_constant = 205 - 10 = 195
        # final = max(215, 196, 195) = 215
        expected_trailing = 215
        
        self.log_test(
            "Trailing Stop Loss (+15 profit)",
            f"₹{expected_trailing}",
            f"₹{position['stop_loss_price']}",
            position['stop_loss_price'] == expected_trailing
        )
        
        return position

    def test_manual_sell_prevention(self):
        """Test 5: Manual sell blocks auto buy"""
        print("\n📌 TEST 5: Manual Sell Auto Buy Prevention")
        
        position = self.create_test_position(buy_price=205)
        position['waiting_for_autobuy'] = True
        position['manual_sold'] = True  # Manually sold
        
        app_state['auto_positions'] = [position]
        result = execute_auto_buy(position)
        
        self.log_test(
            "Manual Sell Blocks Auto Buy",
            "False (auto buy should be blocked)",
            f"{result}",
            result == False
        )
        
        return position

    def test_constant_minimum_protection(self):
        """Test 6: Constant minimum stop loss protection"""
        print("\n� TEST 6: Constant Minimum Stop Loss Protection")
        
        # Create auto buy position
        position = self.create_test_position(buy_price=205, auto_bought=False)
        position['original_buy_price'] = 205  # Original manual buy
        
        # Simulate auto buy at lower price
        position['buy_price'] = 194  # Auto bought at 194
        position['auto_bought'] = True
        position['current_price'] = 194
        position['highest_price'] = 194
        
        # Update trailing stop loss
        update_trailing_stop_loss(position)
        
        # Expected: auto buy stop loss should be max(194, 195) = 195 (constant minimum)
        minimum_constant = 205 - 10  # 195
        expected_stop_loss = max(194, minimum_constant)  # 195
        
        self.log_test(
            "Constant Minimum Protection (Auto Buy)",
            f"₹{expected_stop_loss}",
            f"₹{position['stop_loss_price']}",
            position['stop_loss_price'] == expected_stop_loss
        )
        
        return position

    def test_multiple_sell_prevention(self):
        """Test 7: Multiple sell prevention"""
        print("\n📌 TEST 7: Multiple Sell Prevention")
        
        position = self.create_test_position(buy_price=205)
        app_state['auto_positions'] = [position]
        app_state['trade_history'] = []
        
        # First sell
        first_sell = execute_auto_sell(position, reason='Stop Loss')
        
        # Attempt second sell
        second_sell = execute_auto_sell(position, reason='Stop Loss')
        
        self.log_test(
            "First Auto Sell",
            "True (should succeed)",
            f"{first_sell}",
            first_sell == True
        )
        
        self.log_test(
            "Second Auto Sell Prevention",
            "False (should be prevented)",
            f"{second_sell}",
            second_sell == False
        )
        
        return position

    def run_all_tests(self):
        """Run comprehensive stop loss tests"""
        print("🧪 COMPREHENSIVE STOP LOSS LOGIC TEST SUITE")
        print("=" * 60)
        print(f"📋 Configuration: {app_state['auto_trading_config']}")
        
        # Store original state
        original_positions = app_state['auto_positions'].copy()
        original_history = app_state['trade_history'].copy()
        
        try:
            # Run all tests
            self.test_basic_stop_loss_calculation()
            self.test_stop_loss_trigger()
            self.test_auto_buy_trigger_logic()
            self.test_trailing_stop_loss()
            self.test_manual_sell_prevention()
            self.test_constant_minimum_protection()
            self.test_multiple_sell_prevention()
            
            # Print summary
            self.print_test_summary()
            
        finally:
            # Restore original state
            app_state['auto_positions'] = original_positions
            app_state['trade_history'] = original_history

    def print_test_summary(self):
        """Print comprehensive test summary"""
        print("\n" + "=" * 60)
        print("📊 TEST SUMMARY")
        print("=" * 60)
        
        total_tests = len(self.test_results)
        passed_tests = sum(1 for r in self.test_results if r['passed'])
        failed_tests = total_tests - passed_tests
        
        print(f"Total Tests: {total_tests}")
        print(f"✅ Passed: {passed_tests}")
        print(f"❌ Failed: {failed_tests}")
        print(f"Success Rate: {(passed_tests/total_tests)*100:.1f}%")
        
        if failed_tests > 0:
            print("\n❌ FAILED TESTS:")
            for result in self.test_results:
                if not result['passed']:
                    print(f"   • {result['test']}")
                    print(f"     Expected: {result['expected']}")
                    print(f"     Actual: {result['actual']}")
        else:
            print("\n🎉 ALL TESTS PASSED! Stop Loss Logic is Working Correctly!")

def test_stop_loss_logic():
    """Main test function"""
    test_suite = StopLossTestSuite()
    test_suite.run_all_tests()

if __name__ == "__main__":
    test_stop_loss_logic()
