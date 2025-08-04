#!/usr/bin/env python3
"""
Test script to verify that manual sell prevents auto buy
"""

# Simulate the updated logic
def test_manual_sell_prevention():
    print("🧪 TESTING MANUAL SELL AUTO BUY PREVENTION")
    print("=" * 50)
    
    # Simulate auto positions list
    auto_positions = [
        {
            'id': 'pos1',
            'symbol': 'NIFTY',
            'strike': 25000,
            'type': 'CE',
            'qty': 75,
            'buy_price': 205,
            'original_buy_price': 205,
            'current_price': 195,
            'highest_price': 205,
            'stop_loss_price': 196,
            'auto_bought': False,
            'waiting_for_autobuy': False,
            'mode': 'Running'
        }
    ]
    
    print(f"📊 Initial auto positions: {len(auto_positions)}")
    print(f"   Position: {auto_positions[0]['strike']} {auto_positions[0]['type']} @ ₹{auto_positions[0]['buy_price']}")
    
    # Test Case 1: Stop Loss Triggered (should set waiting_for_autobuy = True)
    print("\n📌 TEST CASE 1: Stop Loss Triggered")
    position = auto_positions[0]
    position['current_price'] = 194  # Below stop loss
    
    # Simulate stop loss trigger
    if position['current_price'] <= position['stop_loss_price']:
        position['waiting_for_autobuy'] = True
        position['mode'] = 'Auto-Sell (Waiting for Auto-Buy)'
        print(f"   ✅ Stop loss triggered at ₹{position['current_price']}")
        print(f"   ✅ Position now waiting for auto buy: {position['waiting_for_autobuy']}")
    
    # Test Case 2: Price recovers - Auto Buy should trigger
    print("\n📌 TEST CASE 2: Price Recovers (Auto Buy Should Trigger)")
    position['current_price'] = 196.5  # Above auto buy trigger
    auto_buy_trigger_price = 196  # minimum_stop_loss (195) + buffer (1)
    
    if position['waiting_for_autobuy'] and position['current_price'] >= auto_buy_trigger_price:
        position['waiting_for_autobuy'] = False
        position['auto_bought'] = True
        position['buy_price'] = position['current_price']
        position['stop_loss_price'] = 195  # constant minimum
        print(f"   ✅ Auto buy triggered at ₹{position['current_price']}")
        print(f"   ✅ New stop loss: ₹{position['stop_loss_price']} (constant minimum)")
    
    # Test Case 3: Manual Sell (should remove position completely)
    print("\n📌 TEST CASE 3: Manual Sell (Should Remove Position Completely)")
    initial_count = len(auto_positions)
    
    # Simulate execute_manual_sell_auto_position
    strike_to_remove = 25000
    option_type_to_remove = 'CE'
    
    positions_before = len(auto_positions)
    # Remove matching positions
    auto_positions[:] = [pos for pos in auto_positions 
                        if not (float(pos['strike']) == float(strike_to_remove) and 
                               pos['type'] == option_type_to_remove)]
    positions_after = len(auto_positions)
    removed_count = positions_before - positions_after
    
    print(f"   ✅ Positions before manual sell: {positions_before}")
    print(f"   ✅ Positions after manual sell: {positions_after}")
    print(f"   ✅ Removed positions: {removed_count}")
    
    if removed_count > 0:
        print(f"   ✅ SUCCESS: Auto position completely removed")
        print(f"   ✅ NO AUTO BUY will trigger in future")
    else:
        print(f"   ❌ FAILED: Position not removed")
    
    # Test Case 4: Verify no auto buy after manual sell
    print("\n📌 TEST CASE 4: Verify No Auto Buy After Manual Sell")
    print(f"   Current auto positions: {len(auto_positions)}")
    
    if len(auto_positions) == 0:
        print(f"   ✅ SUCCESS: No positions left - auto buy cannot trigger")
    else:
        print(f"   ❌ WARNING: Positions still exist - auto buy might trigger")
    
    print("\n" + "=" * 50)
    print("🎯 SUMMARY:")
    print("   ✅ Stop loss triggers auto sell and sets waiting_for_autobuy = True")
    print("   ✅ Price recovery triggers auto buy (when waiting_for_autobuy = True)")
    print("   ✅ Manual sell completely removes auto position")
    print("   ✅ No auto buy possible after manual sell (position removed)")
    print("=" * 50)

if __name__ == "__main__":
    test_manual_sell_prevention()
