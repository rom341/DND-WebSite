import pytest
from battlefield.utils.dice_roller import dice_roller

class TestDiceRoller:
    def test_single_d6(self):
        result, total = dice_roller('1d6')
        
        assert len(result) == 1
        assert 1 <= result[0] <= 6
        assert total == result[0]
        
    def test_multiple_d6(self):
        result, total = dice_roller('3d6')
        
        assert len(result) == 3
        assert all(1 <= r <= 6 for r in result)
        assert total == sum(result)
    
    def test_different_dice_types_d20(self):
        result, total = dice_roller('1d20')
        
        assert len(result) == 1
        assert 1 <= result[0] <= 20
        
    def test_high_number_of_dice(self):
        result, total = dice_roller('5d8')
        
        assert len(result) == 5
        assert all(1 <= r <= 8 for r in result)
    
    def test_large_die_face(self):
        result, total = dice_roller('2d100')
        
        assert len(result) == 2
        assert all(1 <= r <= 100 for r in result)
    
    def test_invalid_input_empty_string(self):
        result, total = dice_roller('')
        
        assert result == []
        assert total == 0
        
    def test_invalid_input_no_d(self):
        result, total = dice_roller('6')
        
        assert result == []
        assert total == 0
    
    def test_invalid_input_non_numeric_dice(self):
        result, total = dice_roller('xd20')
        
        assert result == []
        assert total == 0
        
    def test_invalid_input_non_numeric_faces(self):
        result, total = dice_roller('1dx')
        
        assert result == []
        assert total == 0
    
    def test_invalid_input_negative_dice(self):
        result, total = dice_roller('-1d6')
        
        assert result == []
        assert total == 0
        
    def test_invalid_input_zero_dice(self):
        result, total = dice_roller('0d6')
        
        assert result == []
        assert total == 0
    
    def test_invalid_input_negative_faces(self):
        result, total = dice_roller('1d-6')
        
        assert result == []
        assert total == 0
        
    def test_complex_roll(self):
        result, total = dice_roller('2d4+3')
        
        # Modifiers are not supported
        assert (result, total) == ([], 0)

    def test_number_of_dice_is_limited(self):
        assert len(dice_roller('100d1000')[0]) == 100
        assert dice_roller('101d6') == ([], 0)
        assert dice_roller('1d1001') == ([], 0)
