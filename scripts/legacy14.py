# Earlier regression controls exercise the unchanged deterministic stage.
import check13
from predict14 import frozen
from unittest.mock import patch

if __name__ == '__main__':
    with patch.object(check13.blind13, 'frozen', frozen):
        check13.verify()
