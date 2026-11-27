import sys, os
sys.path.append(os.path.abspath('.'))
import enemigos
frames = getattr(enemigos, '_GLOBAL_CACHE_FRAMES_VOLADOR', None)
print('Frames loaded:', len(frames) if frames is not None else 'None')
