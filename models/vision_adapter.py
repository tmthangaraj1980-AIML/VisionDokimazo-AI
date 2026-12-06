from abc import ABC,abstractmethod
class VisionModel(ABC):
    @abstractmethod
    def predict(self,image,question): pass
