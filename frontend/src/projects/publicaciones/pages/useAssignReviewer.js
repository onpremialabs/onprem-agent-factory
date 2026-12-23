import { useState } from 'react';
import toast from 'react-hot-toast';
import { useArticleStore } from '../store/articleStore';

/**
 * Estado y manejador de «Asignar revisor», compartido por la ejecución y la trazabilidad
 * (#920/#877: la trazabilidad usaba el manejador sin definirlo y la página quedaba en blanco).
 */
export function useAssignReviewer(articleId, t) {
  const { assignReviewer } = useArticleStore();
  const [reviewerEmail, setReviewerEmail] = useState('');
  const [assigning, setAssigning] = useState(false);

  const handleAssignReviewer = async () => {
    if (!reviewerEmail.trim()) { toast.error(t('execution.reviewerEmailRequired')); return; }
    setAssigning(true);
    try {
      await assignReviewer(articleId, reviewerEmail);
      toast.success(t('execution.reviewerAssigned', { email: reviewerEmail }));
      setReviewerEmail('');
    } catch { toast.error(t('execution.reviewerError')); }
    finally { setAssigning(false); }
  };

  return { reviewerEmail, setReviewerEmail, assigning, handleAssignReviewer };
}
