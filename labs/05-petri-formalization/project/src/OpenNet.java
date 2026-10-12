import java.awt.Component;
import java.awt.Container;
import java.awt.EventQueue;
import java.awt.Frame;
import java.io.File;
import java.lang.reflect.Method;
import ua.stetsenkoinna.graphpresentation.PetriNetsFrame;
import ua.stetsenkoinna.graphpresentation.PetriNetsPanel;
import ua.stetsenkoinna.graphpresentation.theme.ThemeManager;
import ua.stetsenkoinna.utils.MessageHelper;

/** Редактор PetriObjModelPaint з одразу відкритим PNML-файлом (сам застосунок аргументів не приймає). */
public class OpenNet {
    public static void main(String[] args) {
        File file = new File(args[0]).getAbsoluteFile();
        EventQueue.invokeLater(() -> {
            ThemeManager.applySavedMode();
            PetriNetsFrame frame = new PetriNetsFrame();
            MessageHelper.setDefaultParent(frame);
            frame.setExtendedState(Frame.MAXIMIZED_BOTH);
            frame.setVisible(true);
            frame.openProjectFile(file);
            // редактор притискає мережу до лівого краю, і підпис крайнього елемента
            // обрізається; відсуваємо всю мережу від краю
            EventQueue.invokeLater(() -> {
                PetriNetsPanel panel = find(frame);
                if (panel != null) {
                    panel.selectAll();
                    panel.moveSelectionBy(60, 10);
                    // публічного способу зняти виділення і підсвітку немає
                    for (String m : new String[] {"clearSelectionState", "setDefaultColorGraphElements"}) {
                        try {
                            Method method = PetriNetsPanel.class.getDeclaredMethod(m);
                            method.setAccessible(true);
                            method.invoke(panel);
                        } catch (ReflectiveOperationException e) {
                            throw new IllegalStateException(e);
                        }
                    }
                    panel.repaint();
                }
            });
        });
    }

    private static PetriNetsPanel find(Container root) {
        for (Component c : root.getComponents()) {
            if (c instanceof PetriNetsPanel p) return p;
            if (c instanceof Container inner) {
                PetriNetsPanel p = find(inner);
                if (p != null) return p;
            }
        }
        return null;
    }
}
