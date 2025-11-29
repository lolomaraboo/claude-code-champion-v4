"""
Security Tests for VPS API

Tests input validation, path traversal protection, and other
security measures.
"""

import sys
import unittest
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / 'vps_api'))

from fastapi import HTTPException
from utils.security import validate_user_id, validate_backup_id, get_safe_path


class TestUserIdValidation(unittest.TestCase):
    """Test user_id validation"""

    def test_valid_alphanumeric_user_id(self):
        """Valid alphanumeric user_id should pass"""
        valid_ids = [
            'Project123',
            'my_project',
            'test-project',
            'Project_123-v2',
        ]

        for user_id in valid_ids:
            try:
                result = validate_user_id(user_id)
                self.assertEqual(result, user_id)
            except HTTPException:
                self.fail(f"Valid user_id '{user_id}' was rejected")

    def test_reject_path_traversal_attempts(self):
        """Should reject path traversal attempts"""
        malicious_ids = [
            '../etc/passwd',
            '../../root',
            'test/../../../etc',
            'test/../../hidden',
        ]

        for user_id in malicious_ids:
            with self.assertRaises(HTTPException) as context:
                validate_user_id(user_id)
            self.assertEqual(context.exception.status_code, 400)
            self.assertIn('path traversal', context.exception.detail.lower())

    def test_reject_absolute_paths(self):
        """Should reject absolute paths"""
        malicious_ids = [
            '/etc/passwd',
            '/root/secrets',
        ]

        for user_id in malicious_ids:
            with self.assertRaises(HTTPException) as context:
                validate_user_id(user_id)
            self.assertEqual(context.exception.status_code, 400)

    def test_reject_special_characters(self):
        """Should reject special characters"""
        malicious_ids = [
            'test;rm -rf',
            'test&&ls',
            'test|cat',
            'test$(whoami)',
            'test`ls`',
        ]

        for user_id in malicious_ids:
            with self.assertRaises(HTTPException) as context:
                validate_user_id(user_id)
            self.assertEqual(context.exception.status_code, 400)

    def test_reject_too_long_user_id(self):
        """Should reject user_id exceeding max length"""
        long_id = 'a' * 101  # Max is 100

        with self.assertRaises(HTTPException) as context:
            validate_user_id(long_id)
        self.assertEqual(context.exception.status_code, 400)
        self.assertIn('too long', context.exception.detail.lower())

    def test_reject_empty_user_id(self):
        """Should reject empty user_id"""
        with self.assertRaises(HTTPException) as context:
            validate_user_id('')
        self.assertEqual(context.exception.status_code, 400)


class TestBackupIdValidation(unittest.TestCase):
    """Test backup_id validation"""

    def test_valid_backup_id(self):
        """Valid backup_id should pass"""
        valid_ids = [
            'backup_20251112_120000',
            'backup_20251231_235959',
        ]

        for backup_id in valid_ids:
            try:
                result = validate_backup_id(backup_id)
                self.assertEqual(result, backup_id)
            except HTTPException:
                self.fail(f"Valid backup_id '{backup_id}' was rejected")

    def test_reject_path_traversal_in_backup_id(self):
        """Should reject path traversal in backup_id"""
        malicious_ids = [
            '../secrets',
            '../../etc/passwd',
            'backup/../../../root',
        ]

        for backup_id in malicious_ids:
            with self.assertRaises(HTTPException) as context:
                validate_backup_id(backup_id)
            self.assertEqual(context.exception.status_code, 400)

    def test_reject_invalid_backup_format(self):
        """Should reject backup_id with dangerous characters"""
        invalid_ids = [
            'backup;rm -rf',
            'backup&&cat',
            '../backup_20251112',
        ]

        for backup_id in invalid_ids:
            with self.assertRaises(HTTPException) as context:
                validate_backup_id(backup_id)
            self.assertEqual(context.exception.status_code, 400)


class TestSafePath(unittest.TestCase):
    """Test safe path construction"""

    def setUp(self):
        self.base_path = Path('/opt/mem0-api/backups')

    def test_safe_path_construction(self):
        """Should construct safe path within base directory"""
        user_id = 'TestProject'
        backup_id = 'backup_20251112_120000'

        safe_path = get_safe_path(self.base_path, user_id, backup_id)

        # Should be within base path
        self.assertTrue(str(safe_path).startswith(str(self.base_path)))
        # Should contain user_id
        self.assertIn(user_id, str(safe_path))
        # Should end with backup_id.json
        self.assertTrue(str(safe_path).endswith(f'{backup_id}.json'))

    def test_safe_path_prevents_traversal(self):
        """Should prevent path traversal attacks"""
        user_id = '../../../etc'
        backup_id = 'passwd'

        with self.assertRaises(HTTPException) as context:
            get_safe_path(self.base_path, user_id, backup_id)

        self.assertEqual(context.exception.status_code, 400)

    def test_safe_path_user_only(self):
        """Should handle user_id only (no backup_id)"""
        user_id = 'TestProject'

        safe_path = get_safe_path(self.base_path, user_id)

        self.assertTrue(str(safe_path).startswith(str(self.base_path)))
        self.assertIn(user_id, str(safe_path))
        self.assertFalse(str(safe_path).endswith('.json'))

    def test_safe_path_resolves_correctly(self):
        """Should resolve symbolic links and relative paths"""
        user_id = 'Project/../Test'

        with self.assertRaises(HTTPException) as context:
            get_safe_path(self.base_path, user_id)

        # Should reject because resolved path escapes base
        self.assertEqual(context.exception.status_code, 400)


class TestInputSanitization(unittest.TestCase):
    """Test input sanitization and injection prevention"""

    def test_sql_injection_patterns(self):
        """Should reject SQL injection patterns"""
        sql_patterns = [
            "'; DROP TABLE users--",
            "1' OR '1'='1",
            "admin'--",
            "' UNION SELECT * FROM passwords--",
        ]

        for pattern in sql_patterns:
            with self.assertRaises(HTTPException):
                validate_user_id(pattern)

    def test_command_injection_patterns(self):
        """Should reject command injection patterns"""
        cmd_patterns = [
            "test;rm -rf /",
            "test&&cat /etc/passwd",
            "test|ls -la",
            "test$(whoami)",
            "test`cat secrets`",
        ]

        for pattern in cmd_patterns:
            with self.assertRaises(HTTPException):
                validate_user_id(pattern)

    def test_xss_patterns(self):
        """Should reject XSS patterns"""
        xss_patterns = [
            "<script>alert('xss')</script>",
            "javascript:alert(1)",
            "<img src=x onerror=alert(1)>",
        ]

        for pattern in xss_patterns:
            with self.assertRaises(HTTPException):
                validate_user_id(pattern)


class TestEdgeCases(unittest.TestCase):
    """Test edge cases and boundary conditions"""

    def test_unicode_characters(self):
        """Should handle unicode characters appropriately"""
        unicode_ids = [
            'project_émoji',
            'проект',
            '项目',
        ]

        # Current implementation should reject non-ASCII
        for user_id in unicode_ids:
            with self.assertRaises(HTTPException):
                validate_user_id(user_id)

    def test_whitespace_handling(self):
        """Should handle whitespace correctly"""
        whitespace_ids = [
            '  leading',
            'trailing  ',
            'mid dle',
            '\ttab',
            '\nnewline',
        ]

        for user_id in whitespace_ids:
            with self.assertRaises(HTTPException):
                validate_user_id(user_id)

    def test_exactly_max_length(self):
        """Should accept user_id exactly at max length"""
        max_length_id = 'a' * 100  # Exactly 100 characters

        try:
            result = validate_user_id(max_length_id)
            self.assertEqual(result, max_length_id)
        except HTTPException:
            self.fail("user_id at max length was rejected")

    def test_null_bytes(self):
        """Should reject null bytes"""
        null_byte_id = 'test\x00hidden'

        with self.assertRaises(HTTPException):
            validate_user_id(null_byte_id)


if __name__ == '__main__':
    unittest.main()
