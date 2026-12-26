import { useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '../api/client';

type Ratings = Record<string, number>;

/** Ratings for one query: 1 relevant, -1 not relevant, 0 none. Updates at once, undoes on failure. */
export function useFeedback(query: string, enabled: boolean) {
  const queryClient = useQueryClient();
  const queryKey = ['feedback', query];
  const { data: ratings = {} } = useQuery<Ratings>({
    queryKey,
    queryFn: ({ signal }) => api.getQueryFeedback(query, signal),
    enabled: enabled && query.length > 0 && query.length <= 300,
  });

  const rate = async (imageId: number, rating: number) => {
    const previous = ratings[imageId] ?? 0;
    const apply = (value: number) =>
      queryClient.setQueryData<Ratings>(queryKey, (old) => ({ ...old, [imageId]: value }));

    await queryClient.cancelQueries({ queryKey });
    apply(rating);
    try {
      await api.submitFeedback(query, imageId, rating);
    } catch {
      apply(previous);
    }
  };

  return { ratings, rate };
}
