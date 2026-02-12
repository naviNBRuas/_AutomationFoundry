import sys
import os
sys.path.insert(0, os.path.abspath("src"))
import unittest
# Import the test module
from tests import test_policy

# Load tests from the module
loader = unittest.TestLoader()
suite = loader.loadTestsFromModule(test_policy)

# Run the tests
runner = unittest.TextTestRunner(verbosity=2)
result = runner.run(suite)

if not result.wasSuccessful():
    sys.exit(1)
